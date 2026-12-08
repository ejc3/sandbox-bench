"""InstaBox (https://api.instabox.sh) sandbox adapter."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

from src.providers.base import ExecResult, SandboxProvider

BASE_URL = "https://api.instabox.sh"


class InstaBoxProvider(SandboxProvider):
    provider_id = "instabox"

    def _req(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        timeout: int = 120,
        extra_headers: dict[str, str] | None = None,
    ) -> tuple[int, dict]:
        key = self.env["INSTABOX_API_KEY"]
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {
            "X-API-Key": key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "ejc3-sandbox-bench/1.0",
        }
        if method in {"POST", "PUT", "PATCH", "DELETE"}:
            headers["Idempotency-Key"] = f"sb-{uuid.uuid4().hex}"
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(
            f"{BASE_URL}{path}",
            data=data,
            method=method,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", "replace")
            raise RuntimeError(f"InstaBox {method} {path} HTTP {e.code}: {err_body[:300]}") from e

    def _wait_state(self, machine_id: str, wanted: set[str], timeout_s: int = 180) -> dict:
        deadline = time.monotonic() + timeout_s
        last_state = None
        while time.monotonic() < deadline:
            _, m = self._req("GET", f"/v1/machines/{machine_id}", timeout=30)
            state = (m.get("state") or "").lower()
            last_state = state
            if state in wanted:
                return m
            if state in {"failed", "error", "deleted", "terminated"}:
                raise RuntimeError(f"InstaBox machine {machine_id} entered state={state}: {m.get('lastError')}")
            time.sleep(0.5)
        raise TimeoutError(f"InstaBox machine {machine_id} timed out waiting for {wanted} (last={last_state})")

    def create(self, run_tag: str) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": f"{run_tag}-{int(time.time()) % 100000}",
            "maxRunMinutes": 15,
            "autoSuspendAfterSeconds": 600,
            "deleteAfterSeconds": 1800,
            "metadata": {"project": "sandbox-bench", "run": run_tag},
        }
        # Prefer 2 vCPU / 4 GiB if accepted; fall back to account default spec if plan has a higher minimum.
        try:
            _, m = self._req("POST", "/v1/machines", {**payload, "vcpus": 2, "memMiB": 4096}, timeout=60)
        except RuntimeError as exc:
            if "HTTP 400" in str(exc) or "HTTP 422" in str(exc):
                _, m = self._req("POST", "/v1/machines", payload, timeout=60)
            else:
                raise
        mid = m.get("machineId") or (m.get("machine") or {}).get("id") or m["id"]
        self._wait_state(mid, {"running"}, timeout_s=180)
        return {"id": mid, "spec": (m.get("machine") or m).get("spec") or {}}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, res = self._req(
            "POST",
            f"/v1/machines/{handle['id']}/exec",
            {"cmd": cmd, "timeoutSeconds": timeout_s, "noHistory": True},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(res.get("exitCode", -1)),
            stdout=res.get("stdout") or "",
            stderr=res.get("stderr") or "",
        )

    def suspend_and_resume(self, handle: dict[str, Any]) -> float | None:
        mid = handle["id"]
        t0 = time.perf_counter()
        self._req("POST", f"/v1/machines/{mid}/suspend", {}, timeout=60)
        self._wait_state(mid, {"suspended", "stopped"}, timeout_s=120)
        self._req("POST", f"/v1/machines/{mid}/resume", {}, timeout=60)
        self._wait_state(mid, {"running"}, timeout_s=120)
        r = self.exec(handle, "echo RESUMED_OK", timeout_s=30)
        if r.exit_code != 0 or "RESUMED_OK" not in r.stdout:
            raise RuntimeError(f"InstaBox post-resume ping failed: {r}")
        return (time.perf_counter() - t0) * 1000.0

    def read_cost(self, handle: dict[str, Any]) -> tuple[float | None, float | None, str | None]:
        try:
            _, u = self._req("GET", f"/v1/machines/{handle['id']}/usage", timeout=15)
            # Check if provider exposes explicit USD cost; otherwise fall back to list rate
            for k in ("estimatedCostUsd", "costUsd", "totalUsd"):
                if u.get(k) is not None:
                    return (float(u[k]), None, "billed")
        except Exception:
            pass
        return (None, None, None)

    def destroy(self, handle: dict[str, Any]) -> None:
        mid = handle["id"]
        self._req("DELETE", f"/v1/machines/{mid}", timeout=60, extra_headers={"X-Confirm-Delete": mid})

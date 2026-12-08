"""Vercel Sandbox adapter using the Vercel Sandbox REST API (/v1/sandboxes)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from src.providers.base import ExecResult, SandboxProvider

BASE_URL = "https://api.vercel.com"


class VercelSandboxProvider(SandboxProvider):
    provider_id = "vercel-sandbox"

    def _req(self, method: str, path: str, body: dict | None = None, timeout: int = 120) -> tuple[int, dict]:
        token = self.env["VERCEL_TOKEN"].strip()
        team_id = self.env["VERCEL_TEAM_ID"].strip()
        sep = "&" if "?" in path else "?"
        url = f"{BASE_URL}{path}{sep}teamId={urllib.parse.quote(team_id)}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "ejc3-sandbox-bench/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", "replace")
            raise RuntimeError(f"Vercel {method} {path} HTTP {e.code}: {err_body[:300]}") from e

    def _wait_running(self, sandbox_id: str, timeout_s: int = 120) -> dict:
        deadline = time.monotonic() + timeout_s
        last_status = None
        while time.monotonic() < deadline:
            _, res = self._req("GET", f"/v1/sandboxes/{sandbox_id}", timeout=30)
            sb = res.get("sandbox") or res
            status = (sb.get("status") or "").lower()
            last_status = status
            if status == "running":
                return sb
            if status in {"failed", "aborted", "stopped", "stopping"}:
                raise RuntimeError(f"Vercel sandbox {sandbox_id} entered status={status}")
            time.sleep(0.3)
        raise TimeoutError(f"Vercel sandbox {sandbox_id} timed out waiting for running (last={last_status})")

    def create(self, run_tag: str) -> dict[str, Any]:
        project_id = self.env["VERCEL_PROJECT_ID"].strip()
        body = {
            "projectId": project_id,
            "resources": {"vcpus": 2},
            "timeout": 300_000,  # 5 minutes in ms
            "runtime": "python3.13",
        }
        try:
            _, res = self._req("POST", "/v1/sandboxes", body, timeout=60)
        except RuntimeError as exc:
            # Fallback to default runtime if python3.13 is unavailable on plan/region
            if "HTTP 400" in str(exc):
                body.pop("runtime", None)
                _, res = self._req("POST", "/v1/sandboxes", body, timeout=60)
            else:
                raise
        sb = res.get("sandbox") or res
        sid = sb["id"]
        self._wait_running(sid, timeout_s=120)
        return {"id": sid}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        sid = handle["id"]
        _, res = self._req(
            "POST",
            f"/v1/sandboxes/{sid}/cmd",
            {"command": "sh", "args": ["-c", cmd]},
            timeout=timeout_s,
        )
        cobj = res.get("command") or res
        cid = cobj["id"]

        # Poll command completion
        deadline = time.monotonic() + timeout_s
        exit_code = None
        while time.monotonic() < deadline:
            _, st = self._req("GET", f"/v1/sandboxes/{sid}/cmd/{cid}?wait=true", timeout=min(60, timeout_s))
            c = st.get("command") or st
            if c.get("exitCode") is not None:
                exit_code = int(c["exitCode"])
                break
            time.sleep(0.2)
        if exit_code is None:
            raise TimeoutError(f"Vercel command {cid} timed out")

        # Fetch stdout/stderr logs
        token = self.env["VERCEL_TOKEN"].strip()
        team_id = self.env["VERCEL_TEAM_ID"].strip()
        log_url = f"{BASE_URL}/v1/sandboxes/{sid}/cmd/{cid}/logs?teamId={urllib.parse.quote(team_id)}"
        req = urllib.request.Request(log_url, headers={"Authorization": f"Bearer {token}"})
        stdout_parts, stderr_parts = [], []
        with urllib.request.urlopen(req, timeout=30) as resp:
            for line in resp.read().decode("utf-8", "replace").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                    if ev.get("stream") == "stderr":
                        stderr_parts.append(ev.get("data", ""))
                    else:
                        stdout_parts.append(ev.get("data", ""))
                except Exception:
                    stdout_parts.append(line + "\n")
        return ExecResult(exit_code=exit_code, stdout="".join(stdout_parts), stderr="".join(stderr_parts))

    def destroy(self, handle: dict[str, Any]) -> None:
        self._req("POST", f"/v1/sandboxes/{handle['id']}/stop", {}, timeout=30)

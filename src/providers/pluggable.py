"""Pluggable adapters for third-party sandbox providers from the Nov 29 list.

Each adapter activates automatically as soon as its required environment
variable(s) are populated in the `sandbox-bench/providers` AWS secret (or
GitHub Actions secrets). SDK imports are lazy so unconfigured providers need
zero extra dependencies.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from src.providers.base import ExecResult, SandboxProvider


def _http_json(
    method: str,
    url: str,
    headers: dict[str, str],
    body: dict | None = None,
    timeout: int = 120,
) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {url} HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}") from e


class E2BProvider(SandboxProvider):
    provider_id = "e2b"

    def create(self, run_tag: str) -> Any:
        from e2b import Sandbox  # type: ignore

        return Sandbox.create(api_key=self.env["E2B_API_KEY"], timeout=300)

    def exec(self, handle: Any, cmd: str, timeout_s: int = 120) -> ExecResult:
        r = handle.commands.run(cmd, timeout=timeout_s)
        return ExecResult(exit_code=int(r.exit_code), stdout=r.stdout or "", stderr=r.stderr or "")

    def destroy(self, handle: Any) -> None:
        handle.kill()


class DaytonaProvider(SandboxProvider):
    provider_id = "daytona"

    def create(self, run_tag: str) -> Any:
        from daytona import Daytona, DaytonaConfig  # type: ignore

        client = Daytona(DaytonaConfig(api_key=self.env["DAYTONA_API_KEY"]))
        sb = client.create()
        return {"client": client, "sb": sb}

    def exec(self, handle: Any, cmd: str, timeout_s: int = 120) -> ExecResult:
        r = handle["sb"].process.exec(cmd, timeout=timeout_s)
        return ExecResult(
            exit_code=int(getattr(r, "exit_code", 0)),
            stdout=getattr(r, "result", "") or getattr(r, "stdout", "") or "",
            stderr=getattr(r, "stderr", "") or "",
        )

    def destroy(self, handle: Any) -> None:
        handle["client"].delete(handle["sb"])


class ModalProvider(SandboxProvider):
    provider_id = "modal"

    def create(self, run_tag: str) -> Any:
        import modal  # type: ignore

        app = modal.App.lookup("sandbox-bench", create_if_missing=True)
        image = modal.Image.debian_slim(python_version="3.12").apt_install("git")
        return modal.Sandbox.create(app=app, image=image, cpu=2.0, memory=4096, timeout=300)

    def exec(self, handle: Any, cmd: str, timeout_s: int = 120) -> ExecResult:
        p = handle.exec("bash", "-lc", cmd, timeout=timeout_s)
        p.wait()
        return ExecResult(exit_code=int(p.returncode or 0), stdout=p.stdout.read(), stderr=p.stderr.read())

    def destroy(self, handle: Any) -> None:
        handle.terminate()


class FlyMachinesProvider(SandboxProvider):
    provider_id = "fly-machines"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.env['FLY_API_TOKEN']}"}

    def create(self, run_tag: str) -> dict[str, Any]:
        app = self.env["FLY_APP_NAME"]
        _, m = _http_json(
            "POST",
            f"https://api.machines.dev/v1/apps/{app}/machines",
            self._headers(),
            {
                "name": f"{run_tag}-{int(time.time()) % 100000}",
                "config": {
                    "image": "python:3.12-slim",
                    "guest": {"cpu_kind": "shared", "cpus": 2, "memory_mb": 4096},
                    "init": {"cmd": ["sleep", "600"]},
                    "auto_destroy": True,
                },
            },
        )
        mid = m["id"]
        _http_json(
            "GET",
            f"https://api.machines.dev/v1/apps/{app}/machines/{mid}/wait?state=started&timeout=60",
            self._headers(),
            timeout=70,
        )
        return {"app": app, "id": mid}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, r = _http_json(
            "POST",
            f"https://api.machines.dev/v1/apps/{handle['app']}/machines/{handle['id']}/exec",
            self._headers(),
            {"cmd": ["/bin/sh", "-c", cmd], "timeout": timeout_s},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(r.get("exit_code", 0)),
            stdout=r.get("stdout") or "",
            stderr=r.get("stderr") or "",
        )

    def destroy(self, handle: dict[str, Any]) -> None:
        _http_json(
            "DELETE",
            f"https://api.machines.dev/v1/apps/{handle['app']}/machines/{handle['id']}?force=true",
            self._headers(),
        )


class BlaxelProvider(SandboxProvider):
    provider_id = "blaxel"

    def _headers(self) -> dict[str, str]:
        return {
            "X-Blaxel-Authorization": f"Bearer {self.env['BLAXEL_API_KEY']}",
            "X-Blaxel-Workspace": self.env["BLAXEL_WORKSPACE"],
        }

    def create(self, run_tag: str) -> dict[str, Any]:
        name = f"{run_tag}-{int(time.time()) % 100000}"
        _, m = _http_json(
            "POST",
            "https://api.blaxel.ai/v0/sandboxes",
            self._headers(),
            {"metadata": {"name": name}, "spec": {"runtime": {"memory": 4096}}},
        )
        return {"name": name, "url": (m.get("metadata") or {}).get("url") or f"https://sbx-{name}.bl.run"}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, r = _http_json(
            "POST",
            f"{handle['url'].rstrip('/')}/process",
            self._headers(),
            {"command": cmd, "waitForCompletion": True, "timeout": timeout_s},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(r.get("exitCode", 0)),
            stdout=r.get("stdout") or r.get("logs") or "",
            stderr=r.get("stderr") or "",
        )

    def destroy(self, handle: dict[str, Any]) -> None:
        _http_json("DELETE", f"https://api.blaxel.ai/v0/sandboxes/{handle['name']}", self._headers())


class KoyebProvider(SandboxProvider):
    provider_id = "koyeb"

    def create(self, run_tag: str) -> Any:
        from koyeb import Sandbox  # type: ignore

        return Sandbox.create(
            image="python:3.12-slim",
            name=f"{run_tag}-{int(time.time()) % 100000}",
            wait_ready=True,
            api_token=self.env["KOYEB_API_TOKEN"],
        )

    def exec(self, handle: Any, cmd: str, timeout_s: int = 120) -> ExecResult:
        r = handle.exec(cmd, timeout=timeout_s)
        return ExecResult(
            exit_code=int(getattr(r, "exit_code", 0)),
            stdout=getattr(r, "stdout", "") or "",
            stderr=getattr(r, "stderr", "") or "",
        )

    def destroy(self, handle: Any) -> None:
        handle.delete()


class CloudflareSandboxProvider(SandboxProvider):
    """Calls a lightweight Cloudflare Sandbox SDK Worker exposing /create, /exec, /destroy."""

    provider_id = "cloudflare-sandbox"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.env['CLOUDFLARE_SANDBOX_TOKEN']}"}

    def create(self, run_tag: str) -> dict[str, Any]:
        base = self.env["CLOUDFLARE_SANDBOX_URL"].rstrip("/")
        _, r = _http_json("POST", f"{base}/create", self._headers(), {"id": run_tag})
        return {"base": base, "id": r.get("id") or run_tag}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, r = _http_json(
            "POST",
            f"{handle['base']}/exec",
            self._headers(),
            {"id": handle["id"], "cmd": cmd, "timeout_s": timeout_s},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(r.get("exitCode", r.get("exit_code", 0))),
            stdout=r.get("stdout") or "",
            stderr=r.get("stderr") or "",
        )

    def destroy(self, handle: dict[str, Any]) -> None:
        _http_json("POST", f"{handle['base']}/destroy", self._headers(), {"id": handle["id"]})


class SpritesProvider(SandboxProvider):
    provider_id = "sprites"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.env['SPRITES_TOKEN']}"}

    def create(self, run_tag: str) -> dict[str, Any]:
        name = f"{run_tag}-{int(time.time()) % 100000}"
        _http_json("POST", "https://api.sprites.dev/v1/sprites", self._headers(), {"name": name})
        return {"name": name}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, r = _http_json(
            "POST",
            f"https://api.sprites.dev/v1/sprites/{handle['name']}/exec",
            self._headers(),
            {"cmd": ["bash", "-lc", cmd], "timeout": timeout_s},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(r.get("exit_code", 0)),
            stdout=r.get("stdout") or "",
            stderr=r.get("stderr") or "",
        )

    def destroy(self, handle: dict[str, Any]) -> None:
        _http_json("DELETE", f"https://api.sprites.dev/v1/sprites/{handle['name']}", self._headers())


class UpstashBoxProvider(SandboxProvider):
    provider_id = "upstash-box"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.env['UPSTASH_BOX_API_KEY']}"}

    def create(self, run_tag: str) -> dict[str, Any]:
        _, r = _http_json("POST", "https://box.upstash.com/v1/boxes", self._headers(), {"name": run_tag})
        return {"id": r["id"]}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        _, r = _http_json(
            "POST",
            f"https://box.upstash.com/v1/boxes/{handle['id']}/exec",
            self._headers(),
            {"command": ["bash", "-lc", cmd], "timeout": timeout_s},
            timeout=timeout_s + 15,
        )
        return ExecResult(
            exit_code=int(r.get("exitCode", r.get("exit_code", 0))),
            stdout=r.get("stdout") or "",
            stderr=r.get("stderr") or "",
        )

    def destroy(self, handle: dict[str, Any]) -> None:
        _http_json("DELETE", f"https://box.upstash.com/v1/boxes/{handle['id']}", self._headers())

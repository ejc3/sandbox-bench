"""Local host baseline adapter (GitHub Actions ubuntu-latest runner)."""
from __future__ import annotations

import subprocess
from typing import Any

from src.providers.base import ExecResult, SandboxProvider


class LocalRunnerProvider(SandboxProvider):
    provider_id = "github-actions"

    def create(self, run_tag: str) -> dict[str, Any]:
        # Already booted; cold_boot_ms measures local shell spawn (~5-15ms) while
        # workload_wall_ms measures compute throughput on GitHub's hosted Linux VM.
        return {"tag": run_tag}

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        p = subprocess.run(
            ["/bin/bash", "-c", cmd],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        return ExecResult(exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)

    def destroy(self, handle: dict[str, Any]) -> None:
        return None

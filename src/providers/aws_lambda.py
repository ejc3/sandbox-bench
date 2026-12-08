"""AWS Lambda MicroVM (Firecracker) benchmark adapter.

Measures true cold-start + warm-exec + standardized workload against our
dedicated `sandbox-bench-probe` Lambda in us-east-2 (3008 MB ~= 1.76 vCPU).
"""
from __future__ import annotations

import base64
import json
import re
import time
import uuid
from typing import Any

import boto3

from src.providers.base import ExecResult, SandboxProvider

# AWS Lambda us-east-2 x86_64 pricing: $0.0000166667 per GB-second + $0.20/1M requests
LAMBDA_USD_PER_GB_SEC = 0.0000166667


def _parse_report(log_b64: str) -> dict[str, float]:
    out: dict[str, float] = {}
    if not log_b64:
        return out
    text = base64.b64decode(log_b64).decode("utf-8", "replace")
    for key, pat in (
        ("init_ms", r"Init Duration:\s+([\d.]+)\s+ms"),
        ("duration_ms", r"(?<!Init )Duration:\s+([\d.]+)\s+ms"),
        ("billed_ms", r"Billed Duration:\s+([\d.]+)\s+ms"),
        ("mem_mb", r"Memory Size:\s+(\d+)\s+MB"),
    ):
        m = re.search(pat, text)
        if m:
            out[key] = float(m.group(1))
    return out


class AwsLambdaProvider(SandboxProvider):
    provider_id = "aws-lambda"

    def _client(self):
        region = self.env.get("SANDBOX_BENCH_LAMBDA_REGION") or self.env.get("AWS_REGION") or "us-east-2"
        return boto3.client("lambda", region_name=region)

    def create(self, run_tag: str) -> dict[str, Any]:
        fn = self.env["SANDBOX_BENCH_LAMBDA_ARN"]
        lam = self._client()
        # Untimed env-var bump forces Lambda to recycle execution environments so the next invoke is a genuine cold start.
        cfg = lam.get_function_configuration(FunctionName=fn)
        env_vars = dict((cfg.get("Environment") or {}).get("Variables") or {})
        env_vars["BENCH_NONCE"] = f"{run_tag}-{uuid.uuid4().hex[:8]}"
        lam.update_function_configuration(FunctionName=fn, Environment={"Variables": env_vars})
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            st = lam.get_function_configuration(FunctionName=fn).get("LastUpdateStatus")
            if st == "Successful":
                break
            if st == "Failed":
                raise RuntimeError("Lambda configuration update failed")
            time.sleep(0.5)
        return {
            "fn": fn,
            "mem_mb": float(cfg.get("MemorySize", 3008)),
            "billed_ms_total": 0.0,
            "init_ms": None,
        }

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        lam = self._client()
        resp = lam.invoke(
            FunctionName=handle["fn"],
            InvocationType="RequestResponse",
            LogType="Tail",
            Payload=json.dumps({"cmd": cmd, "timeout_s": timeout_s}).encode("utf-8"),
        )
        rep = _parse_report(resp.get("LogResult") or "")
        if rep.get("billed_ms"):
            handle["billed_ms_total"] += rep["billed_ms"]
        if rep.get("init_ms") and handle["init_ms"] is None:
            handle["init_ms"] = rep["init_ms"]
        raw = resp["Payload"].read().decode("utf-8", "replace")
        if resp.get("FunctionError"):
            return ExecResult(exit_code=1, stdout="", stderr=raw[:500])
        data = json.loads(raw)
        return ExecResult(
            exit_code=int(data.get("exit_code", 0)),
            stdout=data.get("stdout", ""),
            stderr=data.get("stderr", ""),
        )

    def read_cost(self, handle: dict[str, Any]) -> tuple[float | None, float | None, str | None]:
        gb = handle["mem_mb"] / 1024.0
        hr_rate = gb * 3600.0 * LAMBDA_USD_PER_GB_SEC
        run_usd = gb * (handle["billed_ms_total"] / 1000.0) * LAMBDA_USD_PER_GB_SEC
        return (run_usd, hr_rate, "billed")

    def destroy(self, handle: dict[str, Any]) -> None:
        # Stateless Lambda requires no teardown
        return None

"""Base interface and standardized benchmark execution loop for sandbox providers."""
from __future__ import annotations

import os
import statistics
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from src.cost import compute_cost_summary
from src.workload import ECHO_CMD, GIT_CLONE_CMD, WORKLOAD_CMD, extract_bench_json, summarize_ms


@dataclass
class ExecResult:
    exit_code: int
    stdout: str = ""
    stderr: str = ""


@dataclass
class RoundSample:
    round_index: int
    ok: bool
    error: str | None = None
    cold_boot_ms: float | None = None
    warm_exec_p50_ms: float | None = None
    git_clone_ms: float | None = None
    workload_wall_ms: float | None = None
    workload_inner_ms: float | None = None
    workload_detail: dict[str, Any] | None = None
    suspend_resume_ms: float | None = None
    teardown_ms: float | None = None
    measured_usd: float | None = None
    live_price_hr: float | None = None
    meta: dict[str, Any] = field(default_factory=dict)


class SandboxProvider:
    """Subclass per provider and implement create / exec / destroy (plus optional suspend/resume)."""

    provider_id: str = ""

    def __init__(self, catalog_entry: dict[str, Any], env: dict[str, str] | None = None):
        self.catalog = catalog_entry
        self.env = env if env is not None else dict(os.environ)

    def required_env(self) -> list[str]:
        return list(self.catalog.get("env_vars") or [])

    def is_configured(self) -> tuple[bool, list[str]]:
        missing = [k for k in self.required_env() if not self.env.get(k)]
        return (len(missing) == 0, missing)

    def create(self, run_tag: str) -> Any:
        raise NotImplementedError

    def exec(self, handle: Any, cmd: str, timeout_s: int = 120) -> ExecResult:
        raise NotImplementedError

    def suspend_and_resume(self, handle: Any) -> float | None:
        """Optional: return elapsed ms for suspend -> resume -> ready, or None if unsupported."""
        return None

    def read_cost(self, handle: Any) -> tuple[float | None, float | None, str | None]:
        """Optional: return (measured_run_usd, live_price_hr, basis)."""
        return (None, None, None)

    def destroy(self, handle: Any) -> None:
        raise NotImplementedError

    def run_single_round(self, round_index: int, run_id: str) -> RoundSample:
        tag = f"sb-{run_id}-r{round_index}"
        sample = RoundSample(round_index=round_index, ok=False)
        handle = None
        try:
            t0 = time.perf_counter()
            handle = self.create(tag)
            ping = self.exec(handle, ECHO_CMD, timeout_s=60)
            if ping.exit_code != 0 or "SB_PING_OK" not in (ping.stdout or ""):
                raise RuntimeError(f"initial ping failed (rc={ping.exit_code}): {(ping.stderr or ping.stdout)[:200]}")
            sample.cold_boot_ms = round((time.perf_counter() - t0) * 1000, 1)

            # 5 warm exec RTT pings
            rtts = []
            for _ in range(5):
                ts = time.perf_counter()
                r = self.exec(handle, ECHO_CMD, timeout_s=30)
                if r.exit_code != 0:
                    raise RuntimeError(f"warm exec failed (rc={r.exit_code})")
                rtts.append((time.perf_counter() - ts) * 1000)
            sample.warm_exec_p50_ms = round(statistics.median(rtts), 1)

            # Git clone micro-test (optional skip if image lacks git)
            tg = time.perf_counter()
            gr = self.exec(handle, GIT_CLONE_CMD, timeout_s=60)
            if gr.exit_code == 0 and "CLONE_OK" in (gr.stdout or ""):
                sample.git_clone_ms = round((time.perf_counter() - tg) * 1000, 1)

            # Standardized CPU + JSON + FS + fork workload
            tw = time.perf_counter()
            wr = self.exec(handle, WORKLOAD_CMD, timeout_s=120)
            sample.workload_wall_ms = round((time.perf_counter() - tw) * 1000, 1)
            if wr.exit_code != 0:
                raise RuntimeError(f"workload failed (rc={wr.exit_code}): {(wr.stderr or wr.stdout)[:200]}")
            detail = extract_bench_json(wr.stdout)
            if detail:
                sample.workload_detail = detail
                if detail.get("total_ms") is not None:
                    sample.workload_inner_ms = float(detail["total_ms"])

            # Optional suspend / resume test
            sr_ms = self.suspend_and_resume(handle)
            if sr_ms is not None:
                sample.suspend_resume_ms = round(sr_ms, 1)

            measured_usd, live_price_hr, basis = self.read_cost(handle)
            sample.measured_usd = measured_usd
            sample.live_price_hr = live_price_hr
            if basis:
                sample.meta["cost_basis"] = basis
            sample.ok = True
        except Exception as exc:
            sample.error = f"{type(exc).__name__}: {exc}"
        finally:
            if handle is not None:
                td = time.perf_counter()
                try:
                    self.destroy(handle)
                    sample.teardown_ms = round((time.perf_counter() - td) * 1000, 1)
                except Exception as exc:
                    sample.meta["teardown_error"] = str(exc)
        return sample

    def benchmark(self, rounds: int, run_id: str) -> dict[str, Any]:
        configured, missing = self.is_configured()
        base = {
            "id": self.catalog["id"],
            "name": self.catalog["name"],
            "category": self.catalog.get("category"),
            "tier": self.catalog.get("tier"),
            "spec": self.catalog.get("spec"),
            "nov29_price_rank": self.catalog.get("nov29_price_rank"),
            "free_hours": self.catalog.get("free_hours", 0),
            "free_cadence": self.catalog.get("free_cadence"),
            "signup_url": self.catalog.get("signup_url", ""),
        }
        if not configured:
            return {
                **base,
                "status": "unconfigured",
                "missing_env": missing,
                "rounds": [],
                "metrics": {},
                "cost": compute_cost_summary(
                    self.catalog.get("list_price_hr"),
                    self.catalog.get("idle_price_hr"),
                    self.catalog.get("billing_unit", "second"),
                    None,
                    basis="list-rate",
                ),
            }

        samples = [self.run_single_round(i + 1, run_id) for i in range(rounds)]
        ok_samples = [s for s in samples if s.ok]

        cold = summarize_ms([s.cold_boot_ms for s in ok_samples if s.cold_boot_ms is not None])
        warm = summarize_ms([s.warm_exec_p50_ms for s in ok_samples if s.warm_exec_p50_ms is not None])
        git_s = summarize_ms([s.git_clone_ms for s in ok_samples if s.git_clone_ms is not None])
        w_wall = summarize_ms([s.workload_wall_ms for s in ok_samples if s.workload_wall_ms is not None])
        w_inner = summarize_ms([s.workload_inner_ms for s in ok_samples if s.workload_inner_ms is not None])
        sr = summarize_ms([s.suspend_resume_ms for s in ok_samples if s.suspend_resume_ms is not None])
        td = summarize_ms([s.teardown_ms for s in ok_samples if s.teardown_ms is not None])

        live_prices = [s.live_price_hr for s in ok_samples if s.live_price_hr is not None]
        measured_usds = [s.measured_usd for s in ok_samples if s.measured_usd is not None]
        price_hr = statistics.fmean(live_prices) if live_prices else self.catalog.get("list_price_hr")
        basis = (
            next((s.meta.get("cost_basis") for s in ok_samples if s.meta.get("cost_basis")), None)
            or ("live-rate" if live_prices else "list-rate")
        )

        # Total end-to-end time for one fresh short task (cold boot + workload)
        e2e_vals = [
            s.cold_boot_ms + s.workload_wall_ms
            for s in ok_samples
            if s.cold_boot_ms is not None and s.workload_wall_ms is not None
        ]
        e2e = summarize_ms(e2e_vals)

        status = "ok" if ok_samples else "error"
        return {
            **base,
            "status": status,
            "ok_rounds": len(ok_samples),
            "total_rounds": len(samples),
            "rounds": [asdict(s) for s in samples],
            "metrics": {
                "cold_boot_ms": cold,
                "warm_exec_ms": warm,
                "git_clone_ms": git_s,
                "workload_wall_ms": w_wall,
                "workload_inner_ms": w_inner,
                "e2e_ms": e2e,
                "suspend_resume_ms": sr,
                "teardown_ms": td,
            },
            "cost": compute_cost_summary(
                price_per_hour=price_hr,
                idle_price_per_hour=self.catalog.get("idle_price_hr") if not live_prices else price_hr,
                billing_unit=self.catalog.get("billing_unit", "second"),
                cold_boot_p50_ms=cold.get("p50"),
                basis=basis,
                measured_run_usd=sum(measured_usds) if measured_usds else None,
            ),
        }

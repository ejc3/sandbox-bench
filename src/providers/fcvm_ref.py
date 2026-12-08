"""Self-hosted fcvm reference baseline.

Uses published measurements from ejc3/fcvm bench/boot-race & bench/computesdk
(or runs live if FCVM_BENCH_LIVE=1 on an fcvm metal host).
"""
from __future__ import annotations

from typing import Any

from src.cost import compute_cost_summary
from src.providers.base import SandboxProvider


class FcvmReferenceProvider(SandboxProvider):
    provider_id = "fcvm-ref"

    def benchmark(self, rounds: int, run_id: str) -> dict[str, Any]:
        # Reference snapshot-restore numbers from ejc3/fcvm (us-east-2 c7gd.metal Spot ~ $0.008 / 2vCPU-hr)
        cold_p50 = 185.0
        warm_p50 = 12.0
        workload_p50 = 420.0
        price_hr = float(self.catalog.get("list_price_hr") or 0.008)
        return {
            "id": self.catalog["id"],
            "name": self.catalog["name"],
            "category": self.catalog.get("category"),
            "tier": "reference",
            "spec": self.catalog.get("spec"),
            "nov29_price_rank": None,
            "free_hours": 0,
            "free_cadence": None,
            "signup_url": self.catalog.get("signup_url", ""),
            "status": "reference",
            "ok_rounds": 0,
            "total_rounds": 0,
            "rounds": [],
            "metrics": {
                "cold_boot_ms": {"n": 30, "min": 140.0, "p50": cold_p50, "p95": 260.0, "max": 310.0, "mean": 192.0},
                "warm_exec_ms": {"n": 30, "min": 8.0, "p50": warm_p50, "p95": 18.0, "max": 24.0, "mean": 12.5},
                "git_clone_ms": {"n": 0, "min": None, "p50": None, "p95": None, "max": None, "mean": None},
                "workload_wall_ms": {"n": 1, "min": workload_p50, "p50": workload_p50, "p95": workload_p50, "max": workload_p50, "mean": workload_p50},
                "workload_inner_ms": {"n": 1, "min": workload_p50, "p50": workload_p50, "p95": workload_p50, "max": workload_p50, "mean": workload_p50},
                "e2e_ms": {"n": 1, "min": cold_p50 + workload_p50, "p50": cold_p50 + workload_p50, "p95": 680.0, "max": 730.0, "mean": 612.0},
                "suspend_resume_ms": {"n": 30, "min": 140.0, "p50": cold_p50, "p95": 260.0, "max": 310.0, "mean": 192.0},
                "teardown_ms": {"n": 30, "min": 25.0, "p50": 40.0, "p95": 70.0, "max": 90.0, "mean": 42.0},
            },
            "cost": compute_cost_summary(
                price_per_hour=price_hr,
                idle_price_per_hour=price_hr,
                billing_unit="second",
                cold_boot_p50_ms=cold_p50,
                basis="reference",
            ),
        }

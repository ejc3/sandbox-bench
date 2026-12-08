"""Billing-granularity-aware cost modeling for sandbox workloads."""
from __future__ import annotations

import math

BILLING_UNIT_SECONDS = {
    "ms": 0.001,
    "10ms": 0.01,
    "second": 1.0,
    "minute": 60.0,
    "hour": 3600.0,
    "monthly": 3600.0,  # amortized hourly for comparison
}


def billable_seconds(actual_seconds: float, billing_unit: str) -> float:
    """Round actual runtime up to the provider's billing increment."""
    if actual_seconds <= 0:
        return 0.0
    step = BILLING_UNIT_SECONDS.get((billing_unit or "second").lower(), 1.0)
    return math.ceil(actual_seconds / step) * step


def task_cost_usd(
    active_seconds: float,
    cold_boot_ms: float | None,
    price_per_hour: float | None,
    billing_unit: str = "second",
) -> float | None:
    """Estimated cost in USD for one ephemeral sandbox task (cold boot + active work)."""
    if price_per_hour is None:
        return None
    boot_s = max(0.0, (cold_boot_ms or 0.0) / 1000.0)
    billed_s = billable_seconds(boot_s + active_seconds, billing_unit)
    return (billed_s / 3600.0) * float(price_per_hour)


def compute_cost_summary(
    price_per_hour: float | None,
    idle_price_per_hour: float | None,
    billing_unit: str,
    cold_boot_p50_ms: float | None,
    basis: str = "list-rate",
    measured_run_usd: float | None = None,
) -> dict:
    """Normalize provider pricing into directly comparable workload metrics."""
    short_1k = task_cost_usd(30.0, cold_boot_p50_ms, price_per_hour, billing_unit)
    ci_1k = task_cost_usd(180.0, cold_boot_p50_ms, price_per_hour, billing_unit)
    return {
        "basis": basis,
        "billing_unit": billing_unit,
        "usd_per_hr_active": round(price_per_hour, 4) if price_per_hour is not None else None,
        "usd_per_hr_50pct_idle": (
            round(idle_price_per_hour, 4)
            if idle_price_per_hour is not None
            else (round(price_per_hour, 4) if price_per_hour is not None else None)
        ),
        "usd_per_1k_short_tasks": round(short_1k * 1000, 3) if short_1k is not None else None,
        "usd_per_1k_ci_checks": round(ci_1k * 1000, 3) if ci_1k is not None else None,
        "measured_bench_usd": round(measured_run_usd, 6) if measured_run_usd is not None else None,
    }

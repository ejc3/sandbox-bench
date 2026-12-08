"""CLI entrypoint to run the weekly sandbox provider benchmark."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import uuid
from typing import Any

from src.providers import ADAPTERS

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_secrets_into_env(secret_id: str, region: str, base_env: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Fetch JSON map from AWS Secrets Manager into a copy of env without logging values."""
    import boto3

    env = dict(base_env)
    loaded_keys: list[str] = []
    sm = boto3.client("secretsmanager", region_name=region)
    raw = sm.get_secret_value(SecretId=secret_id)["SecretString"]
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError(f"Secret {secret_id} must be a JSON object")
    for k, v in parsed.items():
        if isinstance(k, str) and v is not None and str(v).strip() != "" and not env.get(k):
            env[k] = str(v).strip()
            loaded_keys.append(k)
    return env, sorted(loaded_keys)


def run_suite(
    catalog_path: pathlib.Path,
    rounds: int = 3,
    only: set[str] | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    catalog = json.loads(catalog_path.read_text())
    now = dt.datetime.now(dt.timezone.utc)
    run_id = now.strftime("%Y%m%d%H%M") + "-" + uuid.uuid4().hex[:4]
    use_env = dict(os.environ) if env is None else dict(env)

    results: list[dict[str, Any]] = []
    for entry in catalog["providers"]:
        pid = entry["id"]
        if only and pid not in only:
            continue
        adapter_name = entry.get("adapter")
        if not adapter_name or adapter_name not in ADAPTERS:
            results.append(
                {
                    "id": pid,
                    "name": entry["name"],
                    "category": entry.get("category"),
                    "tier": entry.get("tier"),
                    "spec": entry.get("spec"),
                    "nov29_price_rank": entry.get("nov29_price_rank"),
                    "free_hours": entry.get("free_hours", 0),
                    "free_cadence": entry.get("free_cadence"),
                    "signup_url": entry.get("signup_url", ""),
                    "status": "catalog-only",
                    "missing_env": entry.get("env_vars") or [],
                    "rounds": [],
                    "metrics": {},
                    "cost": {
                        "basis": "list-rate",
                        "billing_unit": entry.get("billing_unit", "second"),
                        "usd_per_hr_active": entry.get("list_price_hr"),
                        "usd_per_hr_50pct_idle": entry.get("idle_price_hr"),
                        "usd_per_1k_short_tasks": None,
                        "usd_per_1k_ci_checks": None,
                        "measured_bench_usd": None,
                    },
                }
            )
            continue

        provider = ADAPTERS[adapter_name](entry, env=use_env)
        configured, missing = provider.is_configured()
        print(
            f"[sandbox-bench] {pid:20s} configured={configured}"
            + (f" (missing: {', '.join(missing)})" if missing else f" -> running {rounds} round(s)..."),
            flush=True,
        )
        res = provider.benchmark(rounds=rounds, run_id=run_id)
        cold_p50 = (res.get("metrics") or {}).get("cold_boot_ms", {}).get("p50")
        e2e_p50 = (res.get("metrics") or {}).get("e2e_ms", {}).get("p50")
        c1k = (res.get("cost") or {}).get("usd_per_1k_short_tasks")
        print(
            f"[sandbox-bench] {pid:20s} status={res['status']} cold_p50={cold_p50}ms e2e_p50={e2e_p50}ms $/1k_short={c1k}",
            flush=True,
        )
        results.append(res)

    return {
        "schema": "sandbox-bench.v1",
        "run_id": run_id,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": now.strftime("%Y-%m-%d"),
        "rounds": rounds,
        "catalog_source": catalog.get("source"),
        "catalog_source_url": catalog.get("source_url"),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run weekly cloud sandbox provider benchmark.")
    ap.add_argument("--catalog", default=str(ROOT / "catalog" / "providers.json"))
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--providers", default="", help="Comma-separated provider IDs to run (default: all).")
    ap.add_argument("--secret-id", default="", help="Optional AWS Secrets Manager JSON secret ID for provider keys.")
    ap.add_argument("--secret-region", default="us-west-1")
    ap.add_argument("--out", default="", help="Output JSON path (default: history/YYYY-MM-DD.json).")
    args = ap.parse_args(argv)

    env = dict(os.environ)
    if args.secret_id:
        try:
            env, loaded = load_secrets_into_env(args.secret_id, args.secret_region, env)
            print(f"[sandbox-bench] Loaded {len(loaded)} credential key(s) from {args.secret_id}: {loaded}", flush=True)
        except Exception as exc:
            print(f"[sandbox-bench] Warning: could not load secret {args.secret_id}: {exc}", file=sys.stderr)

    only = {p.strip() for p in args.providers.split(",") if p.strip()} or None
    payload = run_suite(pathlib.Path(args.catalog), rounds=args.rounds, only=only, env=env)

    out_path = pathlib.Path(args.out) if args.out else (ROOT / "history" / f"{payload['date']}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n")
    latest_path = out_path.parent / "latest.json"
    if out_path.resolve() != latest_path.resolve():
        latest_path.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"[sandbox-bench] Wrote {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

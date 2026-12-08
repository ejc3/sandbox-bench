"""Unit tests for sandbox-bench harness, cost math, adapters, and rendering."""
from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from src.cost import billable_seconds, compute_cost_summary, task_cost_usd
from src.providers import ADAPTERS
from src.providers.base import ExecResult, SandboxProvider
from src.render import detect_shifts, render_html, render_markdown
from src.workload import ECHO_CMD, GIT_CLONE_CMD, WORKLOAD_CMD, extract_bench_json, summarize_ms

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakeProvider(SandboxProvider):
    provider_id = "fake"

    def __init__(self, entry, env=None, fail_on_exec=False):
        super().__init__(entry, env=env)
        self.fail_on_exec = fail_on_exec
        self.destroyed = 0

    def create(self, run_tag: str):
        return {"id": f"fake-{run_tag}"}

    def exec(self, handle, cmd: str, timeout_s: int = 120) -> ExecResult:
        if self.fail_on_exec:
            raise RuntimeError("boom")
        if cmd == ECHO_CMD:
            return ExecResult(0, "SB_PING_OK\n")
        if cmd == GIT_CLONE_CMD:
            return ExecResult(0, "CLONE_OK\n")
        if cmd == WORKLOAD_CMD:
            return ExecResult(0, 'BENCH_JSON:{"engine":"python3","total_ms":123.4}\n')
        return ExecResult(0, "ok\n")

    def destroy(self, handle) -> None:
        self.destroyed += 1


class TestSandboxBench(unittest.TestCase):
    def test_billing_granularity(self):
        self.assertEqual(billable_seconds(31.0, "second"), 31.0)
        self.assertEqual(billable_seconds(31.0, "minute"), 60.0)
        self.assertEqual(billable_seconds(31.0, "hour"), 3600.0)
        self.assertAlmostEqual(billable_seconds(0.015, "10ms"), 0.02, places=6)

        # Minute billing doubles cost of a 30s task vs second billing at same hourly rate
        c_sec = task_cost_usd(30.0, 0.0, 0.12, "second")
        c_min = task_cost_usd(30.0, 0.0, 0.12, "minute")
        self.assertAlmostEqual(c_min / c_sec, 2.0, places=5)

    def test_workload_json_extract_and_stats(self):
        parsed = extract_bench_json('noise\nBENCH_JSON:{"total_ms":42.5,"cpus":2}\n')
        self.assertEqual(parsed["total_ms"], 42.5)
        st = summarize_ms([10, 20, 30, 40, 50])
        self.assertEqual(st["p50"], 30.0)
        self.assertEqual(st["min"], 10.0)
        self.assertEqual(st["max"], 50.0)

    def test_provider_lifecycle_and_guaranteed_cleanup(self):
        entry = {"id": "fake", "name": "Fake", "env_vars": ["FAKE_KEY"], "list_price_hr": 0.06, "billing_unit": "second"}
        p_unconf = FakeProvider(entry, env={})
        res_u = p_unconf.benchmark(rounds=2, run_id="t1")
        self.assertEqual(res_u["status"], "unconfigured")
        self.assertEqual(res_u["missing_env"], ["FAKE_KEY"])

        p_ok = FakeProvider(entry, env={"FAKE_KEY": "x"})
        res_ok = p_ok.benchmark(rounds=2, run_id="t2")
        self.assertEqual(res_ok["status"], "ok")
        self.assertEqual(p_ok.destroyed, 2)
        self.assertEqual(res_ok["metrics"]["workload_inner_ms"]["p50"], 123.4)

        p_err = FakeProvider(entry, env={"FAKE_KEY": "x"}, fail_on_exec=True)
        res_err = p_err.benchmark(rounds=1, run_id="t3")
        self.assertEqual(res_err["status"], "error")
        self.assertEqual(p_err.destroyed, 1, "destroy() must run even when exec raises")

    def test_catalog_integrity(self):
        cat = json.loads((ROOT / "catalog" / "providers.json").read_text())
        self.assertGreaterEqual(len(cat["providers"]), 20)
        for entry in cat["providers"]:
            if entry.get("adapter"):
                self.assertIn(entry["adapter"], ADAPTERS)

    def test_shift_detection_and_rendering(self):
        prev = {
            "date": "2026-12-01",
            "generated_at": "2026-12-01T00:00:00Z",
            "rounds": 3,
            "results": [
                {
                    "id": "a",
                    "name": "Alpha",
                    "status": "ok",
                    "metrics": {"cold_boot_ms": {"p50": 500.0}, "e2e_ms": {"p50": 900.0}},
                    "cost": compute_cost_summary(0.05, 0.05, "second", 500.0),
                }
            ],
        }
        cur = {
            "date": "2026-12-08",
            "generated_at": "2026-12-08T00:00:00Z",
            "rounds": 3,
            "catalog_source": "Nov 29",
            "catalog_source_url": "https://example.com",
            "results": [
                {
                    "id": "a",
                    "name": "Alpha",
                    "status": "ok",
                    "metrics": {"cold_boot_ms": {"p50": 800.0}, "e2e_ms": {"p50": 1200.0}},
                    "cost": compute_cost_summary(0.05, 0.05, "second", 800.0),
                },
                {
                    "id": "b",
                    "name": "Beta",
                    "status": "ok",
                    "metrics": {"cold_boot_ms": {"p50": 250.0}, "e2e_ms": {"p50": 600.0}},
                    "cost": compute_cost_summary(0.02, 0.02, "second", 250.0),
                },
            ],
        }
        sh = detect_shifts(cur, prev)
        self.assertTrue(sh["has_shifts"])
        self.assertEqual(sh["fastest_live"], "Beta")
        self.assertEqual(sh["cheapest_live"], "Beta")
        md = render_markdown(cur, sh)
        self.assertIn("Beta", md)
        html_out = render_html(cur, [prev, cur], {"top_30_nov29_cheapest": []}, sh)
        self.assertIn("Cloud Sandbox Benchmark Leaderboard", html_out)


if __name__ == "__main__":
    unittest.main()

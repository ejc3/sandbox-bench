"""Render LEADERBOARD.md, docs/index.html, and weekly shift_report.json."""
from __future__ import annotations

import argparse
import html
import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _fmt_ms(v: float | None) -> str:
    if v is None:
        return "—"
    if v >= 1000:
        return f"{v / 1000:.2f}s"
    return f"{v:.0f}ms"


def _fmt_usd(v: float | None, decimals: int = 3) -> str:
    if v is None:
        return "—"
    return f"${v:.{decimals}f}"


def _p50(entry: dict[str, Any], key: str) -> float | None:
    return ((entry.get("metrics") or {}).get(key) or {}).get("p50")


def detect_shifts(current: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
    shifts: list[str] = []
    cur_live = [r for r in current.get("results", []) if r.get("status") == "ok"]
    cur_err = [r for r in current.get("results", []) if r.get("status") == "error"]

    for r in cur_err:
        errs = [s.get("error") for s in r.get("rounds", []) if s.get("error")]
        shifts.append(f"**FAILED**: `{r['name']}` failed all rounds ({errs[0] if errs else 'unknown error'})")

    fastest = min((r for r in cur_live if _p50(r, "cold_boot_ms") is not None and r["id"] != "github-actions"), key=lambda r: _p50(r, "cold_boot_ms"), default=None)
    cheapest = min((r for r in cur_live if (r.get("cost") or {}).get("usd_per_1k_short_tasks") is not None), key=lambda r: r["cost"]["usd_per_1k_short_tasks"], default=None)

    # Flag providers >10x slower than the fastest live sandbox on cold boot or E2E
    fastest_cold = _p50(fastest, "cold_boot_ms") if fastest else None
    fastest_e2e_rec = min((r for r in cur_live if _p50(r, "e2e_ms") is not None and r["id"] != "github-actions"), key=lambda r: _p50(r, "e2e_ms"), default=None)
    fastest_e2e = _p50(fastest_e2e_rec, "e2e_ms") if fastest_e2e_rec else None
    slow_outliers: list[str] = []
    for r in cur_live:
        if r["id"] == "github-actions":
            continue
        c_ms = _p50(r, "cold_boot_ms")
        e_ms = _p50(r, "e2e_ms")
        reasons = []
        if fastest_cold and c_ms and c_ms > fastest_cold * 10.0:
            reasons.append(f"cold boot {c_ms / fastest_cold:.1f}x slower")
        if fastest_e2e and e_ms and e_ms > fastest_e2e * 10.0:
            reasons.append(f"E2E {e_ms / fastest_e2e:.1f}x slower")
        r["slow_outlier"] = bool(reasons)
        r["slow_outlier_reason"] = ", ".join(reasons) if reasons else None
        if reasons:
            slow_outliers.append(f"`{r['name']}` ({', '.join(reasons)})")

    if previous:
        prev_by_id = {r["id"]: r for r in previous.get("results", [])}
        prev_live = [r for r in previous.get("results", []) if r.get("status") == "ok"]
        prev_fastest = min((r for r in prev_live if _p50(r, "cold_boot_ms") is not None and r["id"] != "github-actions"), key=lambda r: _p50(r, "cold_boot_ms"), default=None)
        prev_cheapest = min((r for r in prev_live if (r.get("cost") or {}).get("usd_per_1k_short_tasks") is not None), key=lambda r: r["cost"]["usd_per_1k_short_tasks"], default=None)

        if fastest and prev_fastest and fastest["id"] != prev_fastest["id"]:
            shifts.append(
                f"**NEW FASTEST COLD BOOT**: `{fastest['name']}` ({_fmt_ms(_p50(fastest, 'cold_boot_ms'))}) overtook `{prev_fastest['name']}`"
            )
        if cheapest and prev_cheapest and cheapest["id"] != prev_cheapest["id"]:
            shifts.append(
                f"**NEW CHEAPEST / 1k TASKS**: `{cheapest['name']}` ({_fmt_usd(cheapest['cost']['usd_per_1k_short_tasks'])}) overtook `{prev_cheapest['name']}`"
            )

        for r in cur_live:
            old = prev_by_id.get(r["id"])
            if not old or old.get("status") != "ok":
                shifts.append(f"**NEWLY MEASURED**: `{r['name']}` (cold {_fmt_ms(_p50(r, 'cold_boot_ms'))}, {_fmt_usd((r.get('cost') or {}).get('usd_per_1k_short_tasks'))}/1k short tasks)")
                continue
            old_c, new_c = _p50(old, "cold_boot_ms"), _p50(r, "cold_boot_ms")
            if old_c and new_c and old_c >= 100:
                pct = (new_c - old_c) / old_c * 100.0
                if abs(pct) >= 30.0:
                    verb = "slower" if pct > 0 else "faster"
                    shifts.append(f"**COLD BOOT SHIFT**: `{r['name']}` {abs(pct):.0f}% {verb} ({_fmt_ms(old_c)} -> {_fmt_ms(new_c)})")

    return {
        "date": current.get("date"),
        "has_shifts": len(shifts) > 0,
        "fastest_live": fastest["name"] if fastest else None,
        "cheapest_live": cheapest["name"] if cheapest else None,
        "slow_outliers": slow_outliers,
        "shifts": shifts,
    }


def render_markdown(current: dict[str, Any], shift_report: dict[str, Any]) -> str:
    rows = current.get("results", [])
    measured = [r for r in rows if r.get("status") in ("ok", "reference", "error")]
    measured.sort(key=lambda r: (0 if r["status"] == "ok" else (1 if r["status"] == "reference" else 2), _p50(r, "e2e_ms") or 1e12))
    pending = [r for r in rows if r.get("status") in ("unconfigured", "catalog-only")]
    pending.sort(key=lambda r: (r.get("cost") or {}).get("usd_per_hr_active") or 999.0)

    lines = [
        "# Cloud Sandbox Benchmark Leaderboard",
        "",
        f"Last run: **{current.get('generated_at')}** ({current.get('rounds')} rounds/provider) · "
        f"Catalog baseline: [{current.get('catalog_source')}]({current.get('catalog_source_url')})",
        "",
        "## Live & Reference Results",
        "",
        "| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in measured:
        c = r.get("cost") or {}
        st_label = f"`{r['status']}`" + (" (`>10x slower`)" if r.get("slow_outlier") else "")
        lines.append(
            f"| {r['name']} | {st_label} | {_fmt_ms(_p50(r, 'cold_boot_ms'))} | {_fmt_ms(_p50(r, 'warm_exec_ms'))} "
            f"| {_fmt_ms(_p50(r, 'workload_wall_ms'))} | {_fmt_ms(_p50(r, 'e2e_ms'))} | {_fmt_ms(_p50(r, 'suspend_resume_ms'))} "
            f"| {_fmt_usd(c.get('usd_per_hr_active'), 4)} | {_fmt_usd(c.get('usd_per_1k_short_tasks'), 3)} "
            f"| {_fmt_usd(c.get('usd_per_1k_ci_checks'), 2)} | `{c.get('basis', 'list-rate')}` |"
        )

    if shift_report.get("shifts"):
        lines += ["", "## Weekly Shifts", ""]
        for s in shift_report["shifts"]:
            lines.append(f"- {s}")

    lines += [
        "",
        "## Pluggable & Watchlist Providers (Add Key to `sandbox-bench/providers` to Activate)",
        "",
        "| Provider | Adapter | Nov 29 Price Rank | $/hr (2vCPU/4GB) | Billing Unit | Free Tier | Required Env Key(s) |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for r in pending:
        c = r.get("cost") or {}
        rank = f"#{r['nov29_price_rank']}" if r.get("nov29_price_rank") else "—"
        free = f"{r['free_hours']}h ({r['free_cadence']})" if r.get("free_hours") else "—"
        env_keys = ", ".join(f"`{k}`" for k in (r.get("missing_env") or [])) or "—"
        adapter_state = "ready" if r.get("status") == "unconfigured" else "watchlist"
        lines.append(
            f"| {r['name']} | `{adapter_state}` | {rank} | {_fmt_usd(c.get('usd_per_hr_active'), 4)} "
            f"| {c.get('billing_unit', '—')} | {free} | {env_keys} |"
        )

    return "\n".join(lines) + "\n"


def render_html(current: dict[str, Any], history: list[dict[str, Any]], catalog: dict[str, Any], shift_report: dict[str, Any]) -> str:
    data_blob = json.dumps(
        {
            "current": current,
            "history_dates": [h.get("date") for h in history[-12:]],
            "shift_report": shift_report,
            "top_30_nov29_cheapest": catalog.get("top_30_nov29_cheapest", []),
        }
    ).replace("</", "<\\/")

    title = html.escape(f"Sandbox Bench — {current.get('date', '')}")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  :root {{ --bg:#0b0f17; --card:#131a26; --border:#233047; --text:#e6edf7; --muted:#8fa3bf; --accent:#58a6ff; --ok:#3fb950; --warn:#d29922; --err:#f85149; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); }}
  .wrap {{ max-width:1280px; margin:0 auto; padding:24px 16px 64px; }}
  h1 {{ margin:0 0 6px; font-size:24px; }}
  .sub {{ color:var(--muted); margin-bottom:20px; }}
  .sub a {{ color:var(--accent); text-decoration:none; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:12px; margin-bottom:20px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
  .card .k {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.04em; }}
  .card .v {{ font-size:20px; font-weight:700; margin-top:4px; }}
  .tabs {{ display:flex; gap:8px; margin-bottom:14px; flex-wrap:wrap; }}
  .tab {{ background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 14px; cursor:pointer; font-weight:600; }}
  .tab.active {{ border-color:var(--accent); color:var(--accent); }}
  .panel {{ display:none; overflow-x:auto; background:var(--card); border:1px solid var(--border); border-radius:10px; }}
  .panel.active {{ display:block; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ padding:10px 12px; border-bottom:1px solid var(--border); text-align:left; white-space:nowrap; }}
  th {{ color:var(--muted); font-weight:600; cursor:pointer; user-select:none; }}
  th:hover {{ color:var(--text); }}
  td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .badge {{ display:inline-block; padding:2px 7px; border-radius:999px; font-size:11px; font-weight:600; }}
  .ok {{ background:#12381d; color:var(--ok); }}
  .reference {{ background:#172a45; color:var(--accent); }}
  .error {{ background:#3b1619; color:var(--err); }}
  .unconfigured {{ background:#2f2612; color:var(--warn); }}
  .catalog-only {{ background:#1d2432; color:var(--muted); }}
  .shifts {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:12px 16px; margin-bottom:18px; }}
  code {{ background:#0f1623; padding:2px 5px; border-radius:4px; font-size:12px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Cloud Sandbox Benchmark Leaderboard</h1>
  <div class="sub">
    Weekly automated speed &amp; cost race for AI agent &amp; CI workloads ·
    Run: <strong id="runDate"></strong> ·
    Catalog: <a id="srcLink" target="_blank" rel="noopener">Camilo Corzo Nov 29 Rankings</a>
  </div>

  <div class="cards" id="summaryCards"></div>
  <div class="shifts" id="shiftBox" style="display:none"></div>

  <div class="tabs">
    <button class="tab active" data-tab="live">Live &amp; Reference</button>
    <button class="tab" data-tab="pluggable">Pluggable &amp; Watchlist</button>
    <button class="tab" data-tab="nov29">Nov 29 Top 30 Cheapest</button>
  </div>

  <div class="panel active" id="panel-live"><table id="tbl-live"></table></div>
  <div class="panel" id="panel-pluggable"><table id="tbl-pluggable"></table></div>
  <div class="panel" id="panel-nov29"><table id="tbl-nov29"></table></div>
</div>

<script>
const DATA = {data_blob};
const cur = DATA.current;
document.getElementById("runDate").textContent = cur.generated_at + " (" + cur.rounds + " rounds)";
document.getElementById("srcLink").href = cur.catalog_source_url || "#";

const fmtMs = v => v == null ? "—" : (v >= 1000 ? (v/1000).toFixed(2) + "s" : Math.round(v) + "ms");
const fmtUsd = (v, d=3) => v == null ? "—" : "$" + Number(v).toFixed(d);
const p50 = (r, k) => r.metrics && r.metrics[k] ? r.metrics[k].p50 : null;

const rows = cur.results || [];
const live = rows.filter(r => ["ok","reference","error"].includes(r.status));
const pluggable = rows.filter(r => ["unconfigured","catalog-only"].includes(r.status));

const okOnly = live.filter(r => r.status === "ok" && r.id !== "github-actions");
const fastest = [...okOnly].filter(r => p50(r,"cold_boot_ms") != null).sort((a,b)=>p50(a,"cold_boot_ms")-p50(b,"cold_boot_ms"))[0];
const cheapest = [...okOnly].filter(r => r.cost && r.cost.usd_per_1k_short_tasks != null).sort((a,b)=>a.cost.usd_per_1k_short_tasks-b.cost.usd_per_1k_short_tasks)[0];

document.getElementById("summaryCards").innerHTML = [
  ["Live Measured", okOnly.length + " providers"],
  ["Fastest Cold Boot", fastest ? fastest.name + " (" + fmtMs(p50(fastest,"cold_boot_ms")) + ")" : "—"],
  ["Cheapest / 1k Short Tasks", cheapest ? cheapest.name + " (" + fmtUsd(cheapest.cost.usd_per_1k_short_tasks,3) + ")" : "—"],
  ["Pluggable Ready", pluggable.filter(r=>r.status==="unconfigured").length + " adapters waiting on keys"],
].map(([k,v]) => `<div class="card"><div class="k">${{k}}</div><div class="v">${{v}}</div></div>`).join("");

if (DATA.shift_report && DATA.shift_report.shifts && DATA.shift_report.shifts.length) {{
  const box = document.getElementById("shiftBox");
  box.style.display = "block";
  box.innerHTML = "<strong>Weekly Shifts</strong><ul>" + DATA.shift_report.shifts.map(s=>`<li>${{s}}</li>`).join("") + "</ul>";
}}

function makeSortableTable(elId, cols, items) {{
  let sortIdx = cols.findIndex(c => c.defaultSort);
  let asc = true;
  function draw() {{
    const sorted = [...items].sort((a,b) => {{
      if (sortIdx < 0) return 0;
      const va = cols[sortIdx].val(a), vb = cols[sortIdx].val(b);
      if (va == null && vb == null) return 0;
      if (va == null) return 1;
      if (vb == null) return -1;
      return (va < vb ? -1 : va > vb ? 1 : 0) * (asc ? 1 : -1);
    }});
    const thead = "<thead><tr>" + cols.map((c,i) => `<th class="${{c.num?'num':''}}" data-i="${{i}}">${{c.label}}${{sortIdx===i?(asc?' ▲':' ▼'):''}}</th>`).join("") + "</tr></thead>";
    const tbody = "<tbody>" + sorted.map(r => "<tr>" + cols.map(c => `<td class="${{c.num?'num':''}}">${{c.fmt(r)}}</td>`).join("") + "</tr>").join("") + "</tbody>";
    const el = document.getElementById(elId);
    el.innerHTML = thead + tbody;
    el.querySelectorAll("th").forEach(th => th.onclick = () => {{
      const i = Number(th.dataset.i);
      if (sortIdx === i) asc = !asc; else {{ sortIdx = i; asc = true; }}
      draw();
    }});
  }}
  draw();
}}

makeSortableTable("tbl-live", [
  {{ label:"Provider", val:r=>r.name, fmt:r=>`<strong>${{r.name}}</strong><div style="color:var(--muted);font-size:11px">${{r.spec||""}}</div>` }},
  {{ label:"Status", val:r=>r.status, fmt:r=>`<span class="badge ${{r.status}}">${{r.status}}</span>` + (r.slow_outlier ? ` <span class="badge error" title="${{r.slow_outlier_reason||''}}">&gt;10x slower</span>` : "") }},
  {{ label:"Cold Boot", num:true, defaultSort:true, val:r=>p50(r,"cold_boot_ms"), fmt:r=>fmtMs(p50(r,"cold_boot_ms")) }},
  {{ label:"Warm Exec", num:true, val:r=>p50(r,"warm_exec_ms"), fmt:r=>fmtMs(p50(r,"warm_exec_ms")) }},
  {{ label:"Workload", num:true, val:r=>p50(r,"workload_wall_ms"), fmt:r=>fmtMs(p50(r,"workload_wall_ms")) }},
  {{ label:"E2E Task", num:true, val:r=>p50(r,"e2e_ms"), fmt:r=>fmtMs(p50(r,"e2e_ms")) }},
  {{ label:"Suspend/Resume", num:true, val:r=>p50(r,"suspend_resume_ms"), fmt:r=>fmtMs(p50(r,"suspend_resume_ms")) }},
  {{ label:"$/hr Active", num:true, val:r=>r.cost?.usd_per_hr_active, fmt:r=>fmtUsd(r.cost?.usd_per_hr_active,4) }},
  {{ label:"$/1k Short (30s)", num:true, val:r=>r.cost?.usd_per_1k_short_tasks, fmt:r=>fmtUsd(r.cost?.usd_per_1k_short_tasks,3) }},
  {{ label:"$/1k CI (3m)", num:true, val:r=>r.cost?.usd_per_1k_ci_checks, fmt:r=>fmtUsd(r.cost?.usd_per_1k_ci_checks,2) }},
  {{ label:"Basis", val:r=>r.cost?.basis||"", fmt:r=>`<code>${{r.cost?.basis||"—"}}</code>` }},
], live);

makeSortableTable("tbl-pluggable", [
  {{ label:"Provider", val:r=>r.name, fmt:r=>r.signup_url ? `<a style="color:var(--accent)" href="${{r.signup_url}}" target="_blank" rel="noopener">${{r.name}}</a>` : r.name }},
  {{ label:"State", val:r=>r.status, fmt:r=>`<span class="badge ${{r.status}}">${{r.status==="unconfigured"?"adapter ready":"watchlist"}}</span>` }},
  {{ label:"Nov 29 Rank", num:true, val:r=>r.nov29_price_rank, fmt:r=>r.nov29_price_rank ? "#"+r.nov29_price_rank : "—" }},
  {{ label:"$/hr (2vCPU/4GB)", num:true, defaultSort:true, val:r=>r.cost?.usd_per_hr_active, fmt:r=>fmtUsd(r.cost?.usd_per_hr_active,4) }},
  {{ label:"Billing", val:r=>r.cost?.billing_unit||"", fmt:r=>r.cost?.billing_unit||"—" }},
  {{ label:"Free Tier", num:true, val:r=>-(r.free_hours||0), fmt:r=>r.free_hours ? `${{r.free_hours}}h (${{r.free_cadence}})` : "—" }},
  {{ label:"Required Key(s)", val:r=>(r.missing_env||[]).join(","), fmt:r=>(r.missing_env||[]).map(k=>`<code>${{k}}</code>`).join(" ") || "—" }},
], pluggable);

makeSortableTable("tbl-nov29", [
  {{ label:"Rank", num:true, defaultSort:true, val:r=>r.rank, fmt:r=>"#"+r.rank }},
  {{ label:"Provider", val:r=>r.name, fmt:r=>r.name }},
  {{ label:"$/hr (2vCPU/4GB)", num:true, val:r=>r.price_hr, fmt:r=>fmtUsd(r.price_hr,4) }},
  {{ label:"Billing Unit", val:r=>r.billing_unit, fmt:r=>r.billing_unit }},
  {{ label:"Note", val:r=>r.note||"", fmt:r=>r.note||"—" }},
], DATA.top_30_nov29_cheapest || []);

document.querySelectorAll(".tab").forEach(btn => btn.onclick = () => {{
  document.querySelectorAll(".tab").forEach(b=>b.classList.remove("active"));
  document.querySelectorAll(".panel").forEach(p=>p.classList.remove("active"));
  btn.classList.add("active");
  document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
}});
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render Markdown & HTML leaderboard from benchmark history.")
    ap.add_argument("--history-dir", default=str(ROOT / "history"))
    ap.add_argument("--catalog", default=str(ROOT / "catalog" / "providers.json"))
    ap.add_argument("--md-out", default=str(ROOT / "LEADERBOARD.md"))
    ap.add_argument("--html-out", default=str(ROOT / "docs" / "index.html"))
    ap.add_argument("--shift-out", default=str(ROOT / "history" / "shift_report.json"))
    args = ap.parse_args(argv)

    hdir = pathlib.Path(args.history_dir)
    files = sorted(p for p in hdir.glob("20*.json"))
    if not files:
        latest = hdir / "latest.json"
        if not latest.exists():
            raise SystemExit(f"No history files found in {hdir}")
        files = [latest]

    history = [json.loads(p.read_text()) for p in files]
    current = history[-1]
    previous = history[-2] if len(history) >= 2 else None
    catalog = json.loads(pathlib.Path(args.catalog).read_text())

    shift = detect_shifts(current, previous)
    pathlib.Path(args.shift_out).write_text(json.dumps(shift, indent=2) + "\n")
    pathlib.Path(args.md_out).write_text(render_markdown(current, shift))
    html_out = pathlib.Path(args.html_out)
    html_out.parent.mkdir(parents=True, exist_ok=True)
    html_out.write_text(render_html(current, history, catalog, shift))
    print(f"[render] Rendered {args.md_out}, {args.html_out}, and {args.shift_out} (shifts={len(shift['shifts'])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

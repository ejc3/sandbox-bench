# Cloud Sandbox Benchmark Leaderboard

Last run: **2026-12-08T13:22:17Z** (2 rounds/provider) · Catalog baseline: [Camilo Corzo (@Jccorzot) Nov 29, 2026 Sandbox Providers Rankings](https://x.com/Jccorzot/status/2127213811971088882)

## Live & Reference Results

| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GitHub Actions (ubuntu-latest) | `ok` | 2ms | 1ms | 75ms | 76ms | — | $0.3600 | $6.000 | $24.00 | `list-rate` |
| E2B | `ok` | 919ms | 145ms | 249ms | 1.17s | — | $0.1660 | $1.429 | $8.35 | `list-rate` |
| Modal | `ok` | 1.04s | 112ms | 290ms | 1.33s | — | $0.2380 | $2.116 | $12.03 | `list-rate` |
| Vercel Sandbox | `ok` | 739ms | 415ms | 690ms | 1.43s | — | $0.3410 | $2.936 | $17.14 | `list-rate` |
| AWS Lambda MicroVMs | `ok` | 2.20s | 93ms | 271ms | 2.47s | — | $0.1763 | $1.616 | $8.96 | `billed` |
| Fly.io Machines | `ok` | 3.21s | 201ms | 616ms | 3.83s | — | $0.0350 | $0.331 | $1.79 | `list-rate` |
| InstaBox | `ok` | 4.21s | 1.42s | 1.47s | 5.68s | 13.79s | $0.0170 | $0.165 | $0.87 | `list-rate` |
| AWS EC2 Spot (us-west-1) | `ok` (`>10x slower`) | 13.86s | 759ms | 754ms | 14.61s | — | $0.0537 | $0.656 | $2.89 | `live-spot` |
| Upstash Box | `ok` (`>10x slower`) | 15.04s | 100ms | 337ms | 15.38s | — | $0.2000 | $2.556 | $10.89 | `list-rate` |
| AWS EC2 Spot (us-east-2) | `ok` (`>10x slower`) | 14.95s | 715ms | 687ms | 15.63s | — | $0.0349 | $0.436 | $1.89 | `live-spot` |
| fcvm (self-hosted reference) | `reference` | 185ms | 12ms | 420ms | 605ms | 185ms | $0.0080 | $0.069 | $0.40 | `reference` |
| Blaxel | `error` | — | — | — | — | — | $0.1660 | $1.383 | $8.30 | `list-rate` |

## Weekly Shifts

- **FAILED**: `Blaxel` failed all rounds (RuntimeError: POST https://sbx-sb-202612081322-0188-r1-36332-dlbieq.us-pdx-1.bl.run/process HTTP 403: {"error":{"action":"Stop and report to the user. Credential valid but has no role here. Only a workspace admin can grant access.","code":"FORBIDDEN","dispatch_state":"not_dispatched","do_not":"Do not retry, do not swap credentials, do not try other workspaces.","docs_url":"https://docs.blaxel.ai/Sec)

## Pluggable & Watchlist Providers (Add Key to `sandbox-bench/providers` to Activate)

| Provider | Adapter | Nov 29 Price Rank | $/hr (2vCPU/4GB) | Billing Unit | Free Tier | Required Env Key(s) |
|---|---|---:|---:|---|---|---|
| Agent37 | `watchlist` | #1 | $0.0060 | minute | 829.0h (one time) | `AGENT37_API_KEY` |
| Cathedral | `watchlist` | #2 | $0.0100 | second | — | `CATHEDRAL_API_KEY` |
| Hugging Face Sandboxes | `watchlist` | #3 | $0.0100 | minute | — | `HF_TOKEN` |
| Zipbox | `watchlist` | #7 | $0.0140 | second | 1825.0h (one time) | `ZIPBOX_API_KEY` |
| OpenScale Sandboxes | `watchlist` | #12 | $0.0170 | second | 5882.0h (one time) | `OPENSCALE_API_KEY` |
| Koyeb Sandboxes | `ready` | #23 | $0.0290 | second | — | `KOYEB_API_TOKEN` |
| Beam | `watchlist` | #33 | $0.0440 | ms | — | `BEAM_TOKEN` |
| Northflank | `watchlist` | #49 | $0.0670 | second | 300.0h (every month) | `NORTHFLANK_API_TOKEN` |
| Fly.io Sprites | `ready` | #99 | $0.1650 | hour | 30.0h (every month) | `SPRITES_TOKEN` |
| Daytona | `ready` | #101 | $0.1660 | second | 1208.0h (one time) | `DAYTONA_API_KEY` |
| HopX | `watchlist` | #105 | $0.1660 | second | 1208.0h (one time) | `HOPX_API_KEY` |
| Cloudflare Sandbox SDK (Containers) | `ready` | #122 | $0.1800 | 10ms | 3.1h (every month) | `CLOUDFLARE_SANDBOX_URL`, `CLOUDFLARE_SANDBOX_TOKEN` |
| Namespace | `watchlist` | #124 | $0.1800 | minute | — | `NSC_TOKEN` |

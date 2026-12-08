# Cloud Sandbox Benchmark Leaderboard

Last run: **2026-12-08T13:08:31Z** (2 rounds/provider) · Catalog baseline: [Camilo Corzo (@Jccorzot) Nov 29, 2026 Sandbox Providers Rankings](https://x.com/Jccorzot/status/2127213811971088882)

## Live & Reference Results

| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GitHub Actions (ubuntu-latest) | `ok` | 3ms | 2ms | 63ms | 65ms | — | $0.3600 | $6.000 | $24.00 | `list-rate` |
| E2B | `ok` | 951ms | 160ms | 355ms | 1.31s | — | $0.1660 | $1.429 | $8.35 | `list-rate` |
| Vercel Sandbox | `ok` | 863ms | 432ms | 483ms | 1.35s | — | $0.3410 | $2.936 | $17.14 | `list-rate` |
| AWS Lambda MicroVMs | `ok` | 2.17s | 127ms | 247ms | 2.42s | — | $0.1763 | $1.616 | $8.96 | `billed` |
| Fly.io Machines | `ok` | 2.75s | 201ms | 504ms | 3.25s | — | $0.0350 | $0.321 | $1.78 | `list-rate` |
| Modal | `ok` | 4.65s | 141ms | 287ms | 4.94s | — | $0.2380 | $2.314 | $12.23 | `list-rate` |
| AWS EC2 Spot (us-west-1) | `ok` (`>10x slower`) | 15.08s | 752ms | 753ms | 15.83s | — | $0.0537 | $0.686 | $2.92 | `live-spot` |
| AWS EC2 Spot (us-east-2) | `ok` (`>10x slower`) | 15.27s | 614ms | 831ms | 16.10s | — | $0.0349 | $0.446 | $1.90 | `live-spot` |
| InstaBox | `ok` (`>10x slower`) | 15.42s | 1.42s | 13.44s | 28.86s | 58.39s | $0.0170 | $0.217 | $0.93 | `list-rate` |
| Upstash Box | `ok` (`>10x slower`) | 32.10s | 94ms | 324ms | 32.42s | — | $0.2000 | $3.500 | $11.83 | `list-rate` |
| fcvm (self-hosted reference) | `reference` | 185ms | 12ms | 420ms | 605ms | 185ms | $0.0080 | $0.069 | $0.40 | `reference` |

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
| Blaxel | `ready` | #100 | $0.1660 | second | 1208.0h (one time) | `BLAXEL_API_KEY`, `BLAXEL_WORKSPACE` |
| HopX | `watchlist` | #105 | $0.1660 | second | 1208.0h (one time) | `HOPX_API_KEY` |
| Cloudflare Sandbox SDK (Containers) | `ready` | #122 | $0.1800 | 10ms | 3.1h (every month) | `CLOUDFLARE_SANDBOX_URL`, `CLOUDFLARE_SANDBOX_TOKEN` |
| Namespace | `watchlist` | #124 | $0.1800 | minute | — | `NSC_TOKEN` |

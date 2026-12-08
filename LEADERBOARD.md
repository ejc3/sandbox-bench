# Cloud Sandbox Benchmark Leaderboard

Last run: **2026-12-08T13:03:56Z** (2 rounds/provider) · Catalog baseline: [Camilo Corzo (@Jccorzot) Nov 29, 2026 Sandbox Providers Rankings](https://x.com/Jccorzot/status/2127213811971088882)

## Live & Reference Results

| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GitHub Actions (ubuntu-latest) | `ok` | 2ms | 1ms | 76ms | 78ms | — | $0.3600 | $6.000 | $24.00 | `list-rate` |
| E2B | `ok` | 1.01s | 90ms | 200ms | 1.21s | — | $0.1660 | $1.476 | $8.39 | `list-rate` |
| Vercel Sandbox | `ok` | 976ms | 582ms | 596ms | 1.57s | — | $0.3410 | $2.936 | $17.14 | `list-rate` |
| AWS Lambda MicroVMs | `ok` | 2.62s | 219ms | 418ms | 3.03s | — | $0.1763 | $1.616 | $8.96 | `billed` |
| InstaBox | `ok` | 3.84s | 1.29s | 1.49s | 5.33s | 4.16s | $0.0170 | $0.161 | $0.87 | `list-rate` |
| Upstash Box | `ok` | 5.78s | 132ms | 325ms | 6.11s | — | $0.2000 | $2.000 | $10.33 | `list-rate` |
| AWS EC2 Spot (us-west-1) | `ok` (`>10x slower`) | 14.77s | 699ms | 668ms | 15.44s | — | $0.0537 | $0.671 | $2.91 | `live-spot` |
| AWS EC2 Spot (us-east-2) | `ok` (`>10x slower`) | 15.89s | 808ms | 807ms | 16.70s | — | $0.0349 | $0.446 | $1.90 | `live-spot` |
| fcvm (self-hosted reference) | `reference` | 185ms | 12ms | 420ms | 605ms | 185ms | $0.0080 | $0.069 | $0.40 | `reference` |
| Modal | `error` | — | — | — | — | — | $0.2380 | $1.983 | $11.90 | `list-rate` |
| Fly.io Machines | `error` | — | — | — | — | — | $0.0350 | $0.292 | $1.75 | `list-rate` |

## Weekly Shifts

- **FAILED**: `Modal` failed all rounds (ConflictError: Image builder version 2023.12 is no longer supported by this client version. Use 2025.06 by setting `MODAL_IMAGE_BUILDER_VERSION`, or `image_builder_version` in your `.modal.toml` profile, or ask a workspace manager to raise the workspace's default image builder version or the environment's image builder override. Existing images can still be used with `Image.from_id` or `Image.from_name`.)
- **FAILED**: `Fly.io Machines` failed all rounds (RuntimeError: POST https://api.machines.dev/v1/apps/ejc3-sandbox-bench/machines/83d366cd131418/exec HTTP 400: {"error":"body is missing command: json: cannot unmarshal array into Go struct field machineExecRequestRaw.cmd of type string"}
)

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

# Cloud Sandbox Benchmark Leaderboard

Last run: **2026-12-08T09:33:04Z** (2 rounds/provider) · Catalog baseline: [Camilo Corzo (@Jccorzot) Nov 29, 2026 Sandbox Providers Rankings](https://x.com/Jccorzot/status/2127213811971088882)

## Live & Reference Results

| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GitHub Actions (ubuntu-latest) | `ok` | 2ms | 1ms | 77ms | 79ms | — | $0.3600 | $6.000 | $24.00 | `list-rate` |
| Vercel Sandbox | `ok` | 697ms | 252ms | 378ms | 1.08s | — | $0.3410 | $2.936 | $17.14 | `list-rate` |
| AWS Lambda MicroVMs | `ok` | 2.19s | 153ms | 269ms | 2.46s | — | $0.1763 | $1.616 | $8.96 | `billed` |
| InstaBox | `ok` (`>10x slower`) | 19.86s | 2.03s | 2.16s | 22.02s | 13.22s | $0.0170 | $0.236 | $0.94 | `list-rate` |
| fcvm (self-hosted reference) | `reference` | 185ms | 12ms | 420ms | 605ms | 185ms | $0.0080 | $0.069 | $0.40 | `reference` |
| AWS EC2 Spot (us-east-2) | `error` | — | — | — | — | — | $0.0250 | $0.208 | $1.25 | `list-rate` |
| AWS EC2 Spot (us-west-1) | `error` | — | — | — | — | — | $0.0480 | $0.400 | $2.40 | `list-rate` |

## Weekly Shifts

- **FAILED**: `AWS EC2 Spot (us-east-2)` failed all rounds (AccessDeniedException: An error occurred (AccessDeniedException) when calling the SendCommand operation: User: arn:aws:sts::928413605543:assumed-role/sandbox-bench-runner/GitHubActions is not authorized to perform: ssm:SendCommand on resource: arn:aws:ec2:us-east-2:928413605543:instance/i-0cd45bc72614b2cb1 because no identity-based policy allows the ssm:SendCommand action)
- **FAILED**: `AWS EC2 Spot (us-west-1)` failed all rounds (AccessDeniedException: An error occurred (AccessDeniedException) when calling the SendCommand operation: User: arn:aws:sts::928413605543:assumed-role/sandbox-bench-runner/GitHubActions is not authorized to perform: ssm:SendCommand on resource: arn:aws:ec2:us-west-1:928413605543:instance/i-00bd39b37d8fe84b0 because no identity-based policy allows the ssm:SendCommand action)

## Pluggable & Watchlist Providers (Add Key to `sandbox-bench/providers` to Activate)

| Provider | Adapter | Nov 29 Price Rank | $/hr (2vCPU/4GB) | Billing Unit | Free Tier | Required Env Key(s) |
|---|---|---:|---:|---|---|---|
| Agent37 | `watchlist` | #1 | $0.0060 | minute | 829.0h (one time) | `AGENT37_API_KEY` |
| Cathedral | `watchlist` | #2 | $0.0100 | second | — | `CATHEDRAL_API_KEY` |
| Hugging Face Sandboxes | `watchlist` | #3 | $0.0100 | minute | — | `HF_TOKEN` |
| Zipbox | `watchlist` | #7 | $0.0140 | second | 1825.0h (one time) | `ZIPBOX_API_KEY` |
| OpenScale Sandboxes | `watchlist` | #12 | $0.0170 | second | 5882.0h (one time) | `OPENSCALE_API_KEY` |
| Koyeb Sandboxes | `ready` | #23 | $0.0290 | second | — | `KOYEB_API_TOKEN` |
| Fly.io Machines | `ready` | #28 | $0.0350 | second | 142.0h (every month) | `FLY_API_TOKEN`, `FLY_APP_NAME` |
| Beam | `watchlist` | #33 | $0.0440 | ms | — | `BEAM_TOKEN` |
| Northflank | `watchlist` | #49 | $0.0670 | second | 300.0h (every month) | `NORTHFLANK_API_TOKEN` |
| Fly.io Sprites | `ready` | #99 | $0.1650 | hour | 30.0h (every month) | `SPRITES_TOKEN` |
| E2B | `ready` | #102 | $0.1660 | second | 604.0h (one time) | `E2B_API_KEY` |
| Daytona | `ready` | #101 | $0.1660 | second | 1208.0h (one time) | `DAYTONA_API_KEY` |
| Blaxel | `ready` | #100 | $0.1660 | second | 1208.0h (one time) | `BLAXEL_API_KEY`, `BLAXEL_WORKSPACE` |
| HopX | `watchlist` | #105 | $0.1660 | second | 1208.0h (one time) | `HOPX_API_KEY` |
| Cloudflare Sandbox SDK (Containers) | `ready` | #122 | $0.1800 | 10ms | 3.1h (every month) | `CLOUDFLARE_SANDBOX_URL`, `CLOUDFLARE_SANDBOX_TOKEN` |
| Namespace | `watchlist` | #124 | $0.1800 | minute | — | `NSC_TOKEN` |
| Upstash Box | `ready` | #130 | $0.2000 | second | 2.5h (every month) | `UPSTASH_BOX_API_KEY` |
| Modal | `ready` | #140 | $0.2380 | second | 126.0h (every month) | `MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET` |

# Cloud Sandbox Benchmark Leaderboard

Last run: **2026-12-08T09:14:34Z** (2 rounds/provider) · Catalog baseline: [Camilo Corzo (@Jccorzot) Nov 29, 2026 Sandbox Providers Rankings](https://x.com/Jccorzot/status/2127213811971088882)

## Live & Reference Results

| Provider | Status | Cold Boot (p50) | Warm Exec (p50) | Workload (p50) | E2E Task (p50) | Suspend/Resume | $/hr Active | $/1k Short (30s) | $/1k CI (3m) | Basis |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GitHub Actions (ubuntu-latest) | `ok` | 2ms | 1ms | 97ms | 99ms | — | $0.3600 | $6.000 | $24.00 | `list-rate` |
| Vercel Sandbox | `ok` | 813ms | 417ms | 598ms | 1.41s | — | $0.3410 | $2.936 | $17.14 | `list-rate` |
| AWS Lambda MicroVMs | `ok` | 2.48s | 207ms | 349ms | 2.83s | — | $0.1763 | $1.616 | $8.96 | `billed` |
| InstaBox | `ok` (`>10x slower`) | 19.65s | 1.90s | 1.91s | 21.56s | 14.44s | $0.0170 | $0.236 | $0.94 | `list-rate` |
| fcvm (self-hosted reference) | `reference` | 185ms | 12ms | 420ms | 605ms | 185ms | $0.0080 | $0.069 | $0.40 | `reference` |
| AWS EC2 Spot (us-east-2) | `error` | — | — | — | — | — | $0.0250 | $0.208 | $1.25 | `list-rate` |
| AWS EC2 Spot (us-west-1) | `error` | — | — | — | — | — | $0.0480 | $0.400 | $2.40 | `list-rate` |

## Weekly Shifts

- **FAILED**: `AWS EC2 Spot (us-east-2)` failed all rounds (RuntimeError: EC2 Spot launch failed in us-east-2: An error occurred (UnauthorizedOperation) when calling the RunInstances operation: You are not authorized to perform this operation. User: arn:aws:sts::928413605543:assumed-role/sandbox-bench-runner/GitHubActions is not authorized to perform: ec2:RunInstances on resource: arn:aws:ec2:us-east-2:928413605543:volume/* because no identity-based policy allows the ec2:RunInstances action. Encoded authorization failure message: 1F_jB1B9izxf7uN6ZTsYI2upiEs3dyhasrufaV2aIiPaeUSAOPzmdT_LgEkrgNwG-XDFDyHRCTyLOrL1ZHRcHnrw-anpmiJLiohLFN6vrvN8Pe1nnW8Ys73e7RGHBZRUdflb-D94q10YD3TSukR0gIwCZpHeAP9X95wzAV9qwayqgUtYlCUJxZce9ENyb4KGGG-BmSBNpgWZIvTpo-MKubnhGh3A5ijxCyW5f9hW70ZfAeYeoYNBfcIbCdj39B56CKACXNOvP3Ilw9ulyl1S6S8De_47vtllvxZE52PfEvu5ajlV_DmNwOCi-MGJPc-W219ewK5cmwqrSM9pxeGS6x-Xa4FqD7rABHL9i-GLSYzvjGxazzb8XlSj1oXRkiYTagPl6d6o3rAC4PiCg35jGgtSROvsO_FldDdnPvFEK_wNHoORKPG2YEn-dMEYjPmahn0mZ6zIhZQ-LnNeIc79lw5FYSxDkY5aHB33vze7vKI_VbXOp56QR-TkfEmoW1AhjegRpAmzeyK3_qSlF-W_58o3jsvAUXkEWD_IQAKbfkC8uzq0lPMlVhW7QYYZIe3Db7TVOSWYTao5cS46JU6JlAM88m85yjWIagvKLb3kIwM_UE8TY2DHTDbMqqpCxOrjDFVn4zEG4wb6GNV8dKlTvFMe-a8Diz8xz4ejVVXrOpwt-h8gFNoCl_8NWU31l7WobaiyypVtag0HEEqbCAwvCVVw8uO7oG4bWCysHJIvulb-Nk3GQ2tNc9mkbg)
- **FAILED**: `AWS EC2 Spot (us-west-1)` failed all rounds (RuntimeError: EC2 Spot launch failed in us-west-1: An error occurred (UnauthorizedOperation) when calling the RunInstances operation: You are not authorized to perform this operation. User: arn:aws:sts::928413605543:assumed-role/sandbox-bench-runner/GitHubActions is not authorized to perform: ec2:RunInstances on resource: arn:aws:ec2:us-west-1:928413605543:volume/* because no identity-based policy allows the ec2:RunInstances action. Encoded authorization failure message: cseeuzDS76vOWWh02S4jI1x106BZVSnc6VWv9mYCZ6Tehd561y2zc_1nwKijJhlej3LVg8W_NzFhjbpYp8xTnfeqwO6GgLV0Xk5rx24rLcNqx9Rk8XaJhucIgtWUI4tFRHBdi1f3uBB75QoLvWwzAxFXAJF_o3Ht6mocMlBWeOpFoscXZXju4SVHYOP8KAS9mMNH-DODaT7oRdiZltAVm6dxcOp9n5PKb4ldcCFvGtbDNA23G5LmoDODs9esDCswiqYw-jNREHguR-fW-9mj-_NDvsY71rvqguv6XqsQ8ZXxhh_juX6S82-jBOiqXqwxyIGKULKiTL0cpGkHoUXIGSod5Xx_dUFGw5iImg0arA2rPhLkCGiS8kRtHNdY9e1JFKPSeCwgWgcIh7yJS-wh2aHPIJcnqof8JqbjywfezwoDh8ZboZR1WCoU_0C-CMwViXhgWz-wobtJT2YuzQ9ivJeM36o4vo48tAXmp8194VaGYUUpsNNSy2fgHe4yeBEDLnpYKxORazx2g8H--13DzAxCZJe-fRswoA_GX7dxF_1RzAIRNdlsC63_lzTklBA6jaxnj1lK2cVtd6OoTLs3pGHGcxEqRNIvF_YIjm9wVYbclQmooafuCIGxKo4C89DvsMBFoig79tOj1dfwefPh_NlXIjvQ4loNzfO7XWliKqIMVNS6vUF2m5DaQSGToCmoS3S-zENa-ijmZ558EDAiRzrJQI9HPVanDMbiXq7H4sTxplBLq5K8byAZOA)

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

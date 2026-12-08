# sandbox-bench

Weekly automated latency and cost benchmark across cloud sandbox providers (seeded from [Camilo Corzo's Nov 29, 2026 rankings](https://x.com/Jccorzot/status/2127213811971088882)) to track the fastest and cheapest option for AI agent and short-lived CI workloads.

- **Interactive Leaderboard (GitHub Pages):** https://ejc3.github.io/sandbox-bench/
- **Markdown Table:** [LEADERBOARD.md](LEADERBOARD.md)
- **Catalog:** [catalog/providers.json](catalog/providers.json)

## What every sandbox runs

Each configured provider executes 3 identical rounds (with guaranteed teardown in `finally`):

1. **Cold boot (`cold_boot_ms`)**: API create call through first successful shell exec (`SB_PING_OK`).
2. **Warm exec RTT (`warm_exec_ms`)**: median of 5 consecutive command invocations.
3. **Git shallow clone (`git_clone_ms`)**: shallow clone of a small public repo (when `git` is installed).
4. **Standardized workload (`workload_wall_ms` / `workload_inner_ms`)**: 40k SHA-256 iterations, 2,500-row JSON round-trip, 150-file nested tree create/read/delete, and 25 subprocess spawns.
5. **Suspend / resume (`suspend_resume_ms`)**: measured on providers supporting pause/suspend + resume (e.g., InstaBox).
6. **Billing-granularity-aware cost**: normalizes active hourly rate + billing increment (`10ms`, `second`, `minute`, `hour`) into `$/1,000 short tasks (30s)` and `$/1,000 CI checks (3m)`.

## Activating additional providers

All third-party provider keys live in one AWS Secrets Manager JSON secret (`sandbox-bench/providers` in `us-west-1`, read via least-privilege GitHub OIDC role `sandbox-bench-runner`).

To add a pluggable provider (e.g. `E2B_API_KEY`, `DAYTONA_API_KEY`, `MODAL_TOKEN_ID` + `MODAL_TOKEN_SECRET`, `FLY_API_TOKEN` + `FLY_APP_NAME`, `BLAXEL_API_KEY` + `BLAXEL_WORKSPACE`, `KOYEB_API_TOKEN`, `CLOUDFLARE_SANDBOX_URL` + `CLOUDFLARE_SANDBOX_TOKEN`, `SPRITES_TOKEN`, `UPSTASH_BOX_API_KEY`), add its key(s) to `sandbox-bench/providers` and trigger `Weekly Sandbox Benchmark` (or wait for Monday 10:00 UTC).

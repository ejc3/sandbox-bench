"""Standardized workload payload and statistics helpers.

Every sandbox executes the exact same self-contained payload so CPU, JSON,
filesystem, and subprocess performance are directly comparable across providers.
"""
from __future__ import annotations

import math
import statistics
from typing import Iterable

# Runs in any POSIX shell with python3 (or falls back cleanly to sh/sha256sum).
# Emits a single JSON line prefixed with BENCH_JSON: so callers can parse timing
# breakdown independently of network RTT.
WORKLOAD_CMD = r"""
set -eu
if command -v python3 >/dev/null 2>&1; then
  python3 - <<'PY'
import hashlib, json, os, platform, shutil, subprocess, tempfile, time

t0 = time.perf_counter()

# 1. CPU: 40k SHA-256 iterations over 1 KiB payload (~40 MB hashed)
buf = b"sandbox-bench-workload-v1-" * 40
h = buf
for _ in range(40000):
    h = hashlib.sha256(h).digest()
t_cpu = time.perf_counter()

# 2. JSON parse/serialize: 2,500 structured records
rows = [{"id": i, "k": f"item-{i}", "v": i * 3.14159, "tags": ["a", "b", "c"]} for i in range(2500)]
blob = json.dumps(rows)
parsed = json.loads(blob)
assert len(parsed) == 2500
t_json = time.perf_counter()

# 3. Filesystem: create/write/read/delete 150 small files across 10 dirs (simulates npm/git tree ops)
d = tempfile.mkdtemp(prefix="sb-bench-")
try:
    for g in range(10):
        sub = os.path.join(d, f"d{g}")
        os.mkdir(sub)
        for i in range(15):
            p = os.path.join(sub, f"f{i}.txt")
            with open(p, "w") as f:
                f.write(blob[:4096])
    total_bytes = 0
    for g in range(10):
        for i in range(15):
            with open(os.path.join(d, f"d{g}", f"f{i}.txt"), "r") as f:
                total_bytes += len(f.read())
    assert total_bytes == 150 * 4096
finally:
    shutil.rmtree(d, ignore_errors=True)
t_fs = time.perf_counter()

# 4. Process spawn burst: 25 short subprocesses (simulates CLI/agent tool calls)
for _ in range(25):
    subprocess.run(["/bin/true"], check=True)
t_proc = time.perf_counter()

out = {
    "engine": "python3",
    "arch": platform.machine(),
    "cpus": os.cpu_count() or 0,
    "cpu_ms": round((t_cpu - t0) * 1000, 1),
    "json_ms": round((t_json - t_cpu) * 1000, 1),
    "fs_ms": round((t_fs - t_json) * 1000, 1),
    "proc_ms": round((t_proc - t_fs) * 1000, 1),
    "total_ms": round((t_proc - t0) * 1000, 1),
    "digest": h.hex()[:12],
}
print("BENCH_JSON:" + json.dumps(out))
PY
else
  # Minimal POSIX fallback when python3 is absent (e.g. ultra-minimal Node/Alpine image)
  T0=$(date +%s%3N 2>/dev/null || echo 0)
  i=0
  while [ "$i" -lt 25 ]; do /bin/true; i=$((i + 1)); done
  T1=$(date +%s%3N 2>/dev/null || echo 0)
  echo "BENCH_JSON:{\"engine\":\"sh\",\"arch\":\"$(uname -m)\",\"cpus\":$(nproc 2>/dev/null || echo 0),\"total_ms\":$((T1 - T0))}"
fi
""".strip()

GIT_CLONE_CMD = (
    "rm -rf /tmp/sb-clone && "
    "if command -v git >/dev/null 2>&1; then "
    "git clone --depth 1 --quiet https://github.com/octocat/Hello-World.git /tmp/sb-clone && "
    "rm -rf /tmp/sb-clone && echo CLONE_OK; "
    "else echo CLONE_NO_GIT; fi"
)

ECHO_CMD = "echo SB_PING_OK"


def percentile(values: Iterable[float], p: float) -> float | None:
    vals = sorted(float(v) for v in values if v is not None)
    if not vals:
        return None
    if len(vals) == 1:
        return round(vals[0], 1)
    k = (len(vals) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(vals[int(k)], 1)
    return round(vals[f] + (vals[c] - vals[f]) * (k - f), 1)


def summarize_ms(values: Iterable[float]) -> dict[str, float | int | None]:
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return {"n": 0, "min": None, "p50": None, "p95": None, "max": None, "mean": None}
    return {
        "n": len(vals),
        "min": round(min(vals), 1),
        "p50": percentile(vals, 50),
        "p95": percentile(vals, 95),
        "max": round(max(vals), 1),
        "mean": round(statistics.fmean(vals), 1),
    }


def extract_bench_json(stdout: str) -> dict | None:
    import json

    for line in (stdout or "").splitlines():
        if line.startswith("BENCH_JSON:"):
            try:
                return json.loads(line[len("BENCH_JSON:") :])
            except Exception:
                return None
    return None

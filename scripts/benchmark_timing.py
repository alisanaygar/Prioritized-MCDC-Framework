"""Benchmark per-test wall-clock times and write a shared test_timing.csv.

Timing is independent of cost weighting and of the seeded mutants (mutants
change branch outcomes, not workload), so one benchmark from the clean build
serves every sample. run_experiment_sweep.py reads the output as its shared
timing table.

Usage:
    python scripts/benchmark_timing.py --iterations 1000 \
        --output results/space_congress/test_timing.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"


def resolve_binary(build_dir: Path, module_c: str) -> Path | None:
    name = "test_" + module_c[:-2] + (".exe" if os.name == "nt" else "")
    for cand in (build_dir / "Debug" / name, build_dir / name):
        if cand.exists():
            return cand
    return None


def discover_test_count(binary: Path) -> int:
    """Probe indices until the binary reports an invalid index (returncode 2)."""
    n = 0
    while n < 200:
        p = subprocess.run([str(binary), str(n)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode == 2:
            break
        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark per-test execution times")
    ap.add_argument("--build-dir", type=Path, default=ROOT / "build",
                    help="Build directory with test binaries (default: build)")
    ap.add_argument("--iterations", type=int, default=1000,
                    help="Timing repeats per test (default: 1000)")
    ap.add_argument("--output", type=Path, required=True,
                    help="Output test_timing.csv path")
    ap.add_argument("--raw-output", type=Path, default=None,
                    help="Also write every individual repeat (module,test_idx,rep,time_ms). "
                         "Needed to show the repeat DISTRIBUTION rather than just its mean.")
    ap.add_argument("--src-dir", type=Path, default=SRC_DIR,
                    help="Module sources to enumerate (default: src; automotive/src for the "
                         "automotive experiment)")
    args = ap.parse_args()

    modules = sorted(s.name for s in args.src_dir.glob("*.c"))
    plan = []
    for module_c in modules:
        binary = resolve_binary(args.build_dir, module_c)
        if binary is None:
            print(f"[skip] no binary for {module_c}")
            continue
        plan.extend((module_c, binary, idx)
                    for idx in range(discover_test_count(binary)))

    total = len(plan)
    print(f"Benchmarking {total} tests x {args.iterations} iterations...")

    raw_f = raw_w = None
    if args.raw_output:
        args.raw_output.parent.mkdir(parents=True, exist_ok=True)
        raw_f = args.raw_output.open("w", newline="", encoding="utf-8")
        raw_w = csv.writer(raw_f)
        raw_w.writerow(["module", "test_idx", "rep", "time_ms"])

    rows = []
    for i, (module_c, binary, idx) in enumerate(plan):
        cmd = [str(binary), str(idx)]
        elapsed = 0.0
        for rep in range(args.iterations):
            start = time.perf_counter()
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            dt = (time.perf_counter() - start) * 1000.0
            elapsed += dt
            if raw_w is not None:
                raw_w.writerow([module_c, idx, rep, f"{dt:.4f}"])
        avg_ms = elapsed / args.iterations
        rows.append((module_c, idx, avg_ms))
        if (i + 1) % 10 == 0 or (i + 1) == total:
            print(f"  [{i + 1}/{total}] {module_c}:{idx} avg={avg_ms:.3f} ms",
                  flush=True)

    if raw_f is not None:
        raw_f.close()
        print(f"Wrote {args.raw_output} ({total * args.iterations} repeats)")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "test_idx", "avg_time_ms", "iterations"])
        for module_c, idx, avg_ms in rows:
            w.writerow([module_c, idx, f"{avg_ms:.4f}", args.iterations])
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()

"""Measure dynamic metrics without gcov (portable: Windows/MSVC or POSIX).

Produces data/schemas/dynamic_metrics.csv with, per module:

    - avg_time_ms : real wall-clock time to execute one test invocation,
                    averaged over every test index and ITERATIONS repeats.
    - call_freq   : inter-module call-graph degree = (calls this module ISSUES
                    to other modules) + (calls it RECEIVES from other modules).
                    A real coupling/centrality signal from the cFS call graph.

This replaces measure_dynamic_metrics_gcov.py, which required a GNU/gcov
coverage build and does not run on the MSVC toolchain.

Usage:
    python scripts/measure_dynamic_metrics.py [--iterations 50]
"""

from __future__ import annotations

import argparse
import csv
import glob
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
BUILD_DIR = PROJECT_ROOT / "build"
OUTPUT_PATH = PROJECT_ROOT / "data" / "schemas" / "dynamic_metrics.csv"

FUNC_DEF_RE = re.compile(r"\n(?:int32_t)\s+(\w+)\s*\([^;{]*?\)\s*\{")


def build_function_map() -> Dict[str, str]:
    """Map each public function name to the module (.c file) that defines it."""
    func_to_module: Dict[str, str] = {}
    for src in sorted(SRC_DIR.glob("*.c")):
        text = src.read_text(encoding="utf-8")
        for m in FUNC_DEF_RE.finditer("\n" + text):
            func_to_module[m.group(1)] = src.name
    return func_to_module


def compute_call_degrees(func_to_module: Dict[str, str]) -> Dict[str, int]:
    """Compute inter-module call degree (fan-out + fan-in) per module."""
    modules = sorted({m for m in func_to_module.values()})
    fan_out: Dict[str, int] = {m: 0 for m in modules}
    fan_in: Dict[str, int] = {m: 0 for m in modules}

    call_res = {f: re.compile(r"\b" + re.escape(f) + r"\s*\(") for f in func_to_module}

    for src in sorted(SRC_DIR.glob("*.c")):
        text = src.read_text(encoding="utf-8")
        caller = src.name
        for func, owner in func_to_module.items():
            if owner == caller:
                continue  # skip intra-module calls; we count coupling only
            # count call sites (subtract nothing: this file never defines func)
            n = len(call_res[func].findall(text))
            if n:
                fan_out[caller] += n
                fan_in[owner] += n

    return {m: fan_out[m] + fan_in[m] for m in modules}


def resolve_test_binary(module_c: str) -> Path | None:
    """Locate the test executable for a module (build/Debug on Windows)."""
    stem = module_c[:-2]  # strip .c
    name = "test_" + stem + (".exe" if os.name == "nt" else "")
    for cand in (BUILD_DIR / "Debug" / name, BUILD_DIR / name):
        if cand.exists():
            return cand
    return None


def measure_avg_time_ms(binary: Path, iterations: int) -> float:
    """Average wall-clock ms for one invocation, over all indices x iterations."""
    # Discover the number of test indices (binary returns 2 for an invalid index).
    n_idx = 0
    while n_idx < 200:
        p = subprocess.run([str(binary), str(n_idx)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode == 2:
            break
        n_idx += 1
    if n_idx == 0:
        return 0.0

    total_ms = 0.0
    count = 0
    for idx in range(n_idx):
        cmd = [str(binary), str(idx)]
        for _ in range(iterations):
            start = time.perf_counter()
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            total_ms += (time.perf_counter() - start) * 1000.0
            count += 1
    return total_ms / count if count else 0.0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Measure dynamic metrics (no gcov)")
    ap.add_argument("--iterations", type=int, default=50,
                    help="Timing repeats per test index (default: 50)")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    func_to_module = build_function_map()
    degrees = compute_call_degrees(func_to_module)

    modules: List[str] = sorted({s.name for s in SRC_DIR.glob("*.c")})
    print(f"Measuring dynamic metrics for {len(modules)} modules "
          f"({args.iterations} iterations each)...")

    rows = []
    for module_c in modules:
        binary = resolve_test_binary(module_c)
        if binary is None:
            print(f"  [skip] no test binary for {module_c}")
            continue
        avg_ms = measure_avg_time_ms(binary, args.iterations)
        call_freq = degrees.get(module_c, 0)
        rows.append((module_c, avg_ms, call_freq))
        print(f"  {module_c:26} avg_time={avg_ms:7.3f} ms  call_freq={call_freq}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "avg_time_ms", "call_freq"])
        for module_c, avg_ms, call_freq in rows:
            w.writerow([module_c, f"{avg_ms:.6f}", call_freq])

    print(f"\nWrote dynamic metrics for {len(rows)} modules to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

"""Static and dynamic cost-model inputs for the automotive modules.

Same six metrics as the IAC experiment, measured the same way:
    static   cc, nloc, params, halstead   lizard, summed per file
    dynamic  avg_time_ms                  mean benchmarked per-vector time (uninstrumented)
             call_freq                    gcov branches taken while running the module's vectors

Writes automotive/data/static_metrics.csv, dynamic_metrics.csv and phase_times.json
(the measured analysis-phase durations that the wasted-cost model charges to
ordering-aware strategies).

Usage:
    python automotive/tools/measure_metrics.py --timing results/automotive/test_timing.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import pandas as pd

AUTO = Path(__file__).resolve().parent.parent
DATA = AUTO / "data"


def static_metrics() -> dict:
    out = subprocess.run(["lizard", "--csv", str(AUTO / "src")], capture_output=True,
                         text=True, check=True).stdout
    agg: dict = {}
    for row in csv.reader(out.splitlines()):
        try:
            nloc, ccn, tokens, params = int(row[0]), int(row[1]), int(row[2]), int(row[3])
        except (ValueError, IndexError):
            continue
        mod = Path(row[6] if len(row) > 6 and row[6].strip() else row[5].split(":")[0]).name
        a = agg.setdefault(mod, dict(cc=0, nloc=0, params=0, halstead=0))
        a["cc"] += ccn; a["nloc"] += nloc; a["params"] += params; a["halstead"] += tokens
    return agg


def call_freq() -> dict:
    """gcov 'branch N taken X' totals for each module while its own vectors run."""
    mods = sorted(p.stem for p in (AUTO / "src").glob("*.c"))
    res = {}
    with tempfile.TemporaryDirectory() as td:
        for m in mods:
            d = Path(td) / m
            d.mkdir()
            srcs = [str(p) for p in sorted((AUTO / "src").glob("*.c"))]
            subprocess.run(["gcc", "-O0", "-g", "--coverage", "-I", str(AUTO / "include"),
                            "-o", "drv", str(AUTO / "tests" / f"test_{m}.c")] + srcs,
                           cwd=d, check=True, capture_output=True)
            i = 0
            while subprocess.run([str(d / "drv"), str(i)], cwd=d,
                                 capture_output=True).returncode != 2:
                i += 1
            subprocess.run(["gcov", "-b", "-c", f"drv-{m}.gcda"], cwd=d, capture_output=True)
            g = d / f"{m}.c.gcov"
            taken = sum(int(x) for x in re.findall(r"^branch\s+\d+\s+taken\s+(\d+)",
                                                   g.read_text(encoding="utf-8"), re.M))
            res[m + ".c"] = taken
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--timing", type=Path, required=True)
    args = ap.parse_args()

    t0 = time.perf_counter()
    st = static_metrics()
    t_lizard = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    cf = call_freq()
    t_gcov = (time.perf_counter() - t0) * 1000

    timing = pd.read_csv(args.timing).groupby("module").avg_time_ms.mean()
    assert set(st) == set(cf) == set(timing.index), "module sets differ"

    with (DATA / "static_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "cc", "nloc", "params", "halstead"])
        for m in sorted(st):
            w.writerow([m, st[m]["cc"], st[m]["nloc"], st[m]["params"], st[m]["halstead"]])
    with (DATA / "dynamic_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "avg_time_ms", "call_freq"])
        for m in sorted(cf):
            w.writerow([m, f"{timing[m]:.6f}", cf[m]])
    (DATA / "phase_times.json").write_text(json.dumps(
        dict(lizard_ms=round(t_lizard, 1), gcov_dynamic_ms=round(t_gcov, 1)), indent=2))
    print(f"lizard {t_lizard:.0f} ms, gcov {t_gcov:.0f} ms; wrote metrics to {DATA}")


if __name__ == "__main__":
    main()

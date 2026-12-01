"""Space-Congress experiment sweep: 10 weightings x 5 fault tiers = 50 samples.

Design
------
- Per-test wall-clock timing is INDEPENDENT of the cost weighting (weighting only
  changes test ORDER), so we benchmark once (reuse results/space_congress/test_timing.csv,
  1000 iterations via scripts/benchmark_timing.py) and derive every sample's TTFFD
  from it. Each module carries a representative computational workload
  (include/cfs_workload.h), so per-test times span ~5x and execution time is a
  genuine ordering signal, not a constant.
- Fault placement is varied with per-module MUT_<MODULE>_D mutant macros. Each scenario
  is a fresh build; detection (which test index first exposes each module's fault) is
  order-independent, so it is computed once per scenario and reused across weightings.
  Every tier carries the same fault-depth multiset {1..6} so the tier axis isolates
  cost; see the SCENARIOS comment. Only the 6 seeded faults count -- propagated
  failures are excluded because their depths are uncontrolled.

Baseline control
    Mean over 30 seeded RANDOM module orders (N_BASELINE_PERMS), not the
    alphabetical order: module names correlate with fault placement, which let the
    alphabetical baseline detect high-tier faults for free. No single
    order_baseline.csv represents it; see baseline_mean_rows().

Strategies compared against that baseline
    strict      : module blocks in descending cost order (computed for the record;
                  not plotted -- the figures compare baseline/diversified/interleaved)
    diversified : tercile weighted round-robin of the cost ranking (module blocks)
    interleaved : geometrically widening test-level round-robin; cycle c runs
                  the next 2**c tests of every module (1, 2, 4, 8, ...),
                  modules visited in time-density order (cost per ms) within
                  every cycle. Bounds worst-case detection delay regardless of
                  fault placement, reaches late-detecting tests quickly, and
                  front-loads cheap high-value tests so wall-clock TTFFD
                  benefits from the time spread.

Scenarios (6 seeded mutants each): t1_highest ... t5_lowest cost tiers.

Outputs
    results/scg_<scenario>_<wNN>/   -> config.yaml, prioritized_modules.csv,
                                        order_*.csv, fault_results.csv, fault_summary.csv
    results/space_congress/summary.csv
    results/space_congress/fig_*.pdf / .svg / .png

Usage
    python scripts/run_experiment_sweep.py
"""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SHARED_TIMING = RESULTS / "space_congress" / "test_timing.csv"
# Optional: every individual repeat behind the timing means, from
#   benchmark_timing.py --raw-output. Present -> the repeat-distribution figure is
#   emitted; absent -> silently skipped, since it is an 8 MB artefact.
RAW_TIMING = RESULTS / "space_congress" / "test_timing_raw.csv"
OUT_DIR = RESULTS / "space_congress"

# In-figure titles are suppressed: every figure is placed in the paper with a LaTeX
# \caption{}, so a title drawn inside the axes duplicates it and eats vertical space
# that the plot can use. Set True to render them for standalone viewing.
SHOW_FIG_TITLES = False
PY = sys.executable

# ---------------------------------------------------------------------------
# Experiment definition
# ---------------------------------------------------------------------------
WEIGHTINGS: List[Tuple[str, dict]] = [
    ("w01_baseline",     dict(structural_weight=0.65, dynamic_weight=0.35, w_cc=0.25, w_nloc=0.30, w_params=0.15, w_halstead=0.30, w_time=0.60, w_calls=0.40)),
    ("w02_structural",   dict(structural_weight=1.00, dynamic_weight=0.00, w_cc=0.25, w_nloc=0.30, w_params=0.15, w_halstead=0.30, w_time=0.50, w_calls=0.50)),
    ("w03_dynamic",      dict(structural_weight=0.00, dynamic_weight=1.00, w_cc=0.25, w_nloc=0.30, w_params=0.15, w_halstead=0.30, w_time=0.60, w_calls=0.40)),
    ("w04_cc_dominant",  dict(structural_weight=0.85, dynamic_weight=0.15, w_cc=0.70, w_nloc=0.10, w_params=0.05, w_halstead=0.15, w_time=0.50, w_calls=0.50)),
    ("w05_halstead",     dict(structural_weight=0.85, dynamic_weight=0.15, w_cc=0.15, w_nloc=0.15, w_params=0.05, w_halstead=0.65, w_time=0.50, w_calls=0.50)),
    ("w06_size_nloc",    dict(structural_weight=0.80, dynamic_weight=0.20, w_cc=0.15, w_nloc=0.60, w_params=0.10, w_halstead=0.15, w_time=0.50, w_calls=0.50)),
    ("w07_coupling",     dict(structural_weight=0.30, dynamic_weight=0.70, w_cc=0.25, w_nloc=0.25, w_params=0.25, w_halstead=0.25, w_time=0.15, w_calls=0.85)),
    ("w08_time_driven",  dict(structural_weight=0.30, dynamic_weight=0.70, w_cc=0.25, w_nloc=0.25, w_params=0.25, w_halstead=0.25, w_time=0.90, w_calls=0.10)),
    ("w09_equal_struct", dict(structural_weight=0.70, dynamic_weight=0.30, w_cc=0.25, w_nloc=0.25, w_params=0.25, w_halstead=0.25, w_time=0.50, w_calls=0.50)),
    ("w10_balanced5050", dict(structural_weight=0.50, dynamic_weight=0.50, w_cc=0.25, w_nloc=0.25, w_params=0.20, w_halstead=0.30, w_time=0.50, w_calls=0.50)),
]

# Risk-diversified ordering: weighted round-robin across cost terciles, drawing
# (high, mid, low) modules per cycle. Front-loads high-cost modules while giving
# low-cost modules regular early slots -> bounds the worst-case detection delay.
# This ratio is the robustness knob: (inf,0,0) == strict cost sort (max gain,
# max risk); (1,1,1) == pure round-robin (min gain, min risk). 3:1:2 halves the
# placement-sensitivity range and roughly halves the low-cost worst case.
DIVERSIFY_RATIO = (3, 1, 2)

# Baseline control. An alphabetical module order is a confound here: module names
# correlate with fault placement, so the baseline picks up high-tier faults for
# free (adcs_detumble.c and adcs_mode_select.c are alphabetical positions 1-2 AND
# two of the six t1_highest faults) and is starved in the low tiers. The unbiased
# control is a random module order; metrics are averaged over N_BASELINE_PERMS
# seeded permutations so no single lucky draw sets the reference point. The same
# permutations are reused for every weighting x scenario cell, so the control is
# fixed and cross-tier differences reflect fault placement only.
N_BASELINE_PERMS = 30
BASELINE_SEED = 20260730

# ---------------------------------------------------------------------------
# Wasted project time
# ---------------------------------------------------------------------------
# "Waste" = wall-clock a developer spends before verification has told them what
# they need to know. Phase costs measured on the reference machine (MSVC Debug,
# 30 modules + 30 test drivers); T_SUITE is derived from the timing table.
T_ANALYSIS_MS = 5838.0    # lizard 309 + gcov dynamic 4305 + cost sort 637 + enumerate 586
T_COMPILE_MS = 28500.0    # cmake configure + full build
# Only an ordering-aware strategy pays the analysis bill; a random order needs no
# metrics at all. That asymmetry is the whole point of tracking overhead here.
ANALYSIS_FREE = ("baseline",)

# Escape-cost multipliers. A fault costs more to recover from the later the stage that
# catches it (Boehm's cost-of-change curve). In this fault model every mutant is a
# logic fault: static analysis catches none of them and they all compile, so all six
# escape into the verification campaign -- the expensive stage, and in an aerospace
# programme the schedule's long pole. Hence the running multiplier dominates.
ESCAPE = dict(analysis=1.0, compile=3.0, running=10.0)

# Aerospace regime. The measured suite runs in ~3 s because each vector is a
# millisecond of host CPU. A real campaign runs hardware-in-the-loop in real time, so
# each vector costs orders of magnitude more while the suite STRUCTURE is unchanged.
# Scaling per-vector duration by k scales TTFFD and the APFD residual exactly by k and
# leaves APFD itself invariant, so this extrapolation is exact under that assumption --
# it is a change of time unit, not a re-simulation.
CAMPAIGN_HOURS = 72.0
CAMPAIGN_MS = CAMPAIGN_HOURS * 3600.0 * 1000.0

# The requested 0.15/0.35/0.50 form, kept as a comparison column only. At the measured
# 3 s suite scale it is dominated by the compile constant (~87% of the total) and
# dilutes the ordering effect it is meant to measure by roughly 9x.
W_LITERAL = dict(analysis=0.15, compile=0.35, running=0.50)

# All 30 modules partitioned into 5 cost-tiers (sextiles of the w01 cost ranking).
# Every source file carries a mutant and is a fault in exactly one scenario, so
# faults span the entire codebase across the full cost spectrum.
#
# DEPTH CONTROL. "Fault depth" is the index of the first test vector that exposes a
# module's mutant. It, not cost tier, is what determines how fast a breadth-first
# order finds a fault: depth explains ~94% of the per-fault variance in interleaved
# gain, cost tier only ~11%. The earlier one-mutant-per-module setup left depth
# uncontrolled and badly confounded with tier (mean depth 3.67 in t1 and 4.33 in t4
# versus 1.00 in t5), so the per-tier figures were reading a depth effect as a cost
# effect. Each tier now carries the depth multiset {1,2,3,4,5,6} exactly, via the
# MUT_<MODULE>_D mutants (uniform operator: decision negation, so the mutation
# operator cannot vary across tiers either). Depth is assigned by the perfect
# matching that minimises deviation from "d-th most expensive module hosts depth d",
# brute-forced over all 6! permutations and tie-broken lexicographically; a rigid
# cost-rank rule is infeasible because each module only admits a sparse depth set.
SCENARIOS: Dict[str, List[str]] = {
    "t1_highest": ["MUT_FDIR_FAULT_ISOLATE_D", "MUT_ADCS_MODE_SELECT_D", "MUT_ADCS_DETUMBLE_D",
                   "MUT_OBC_HEALTH_MON_D", "MUT_PAYLOAD_IMAGING_D", "MUT_COMM_PACKET_ROUTER_D"],
    "t2_high":    ["MUT_ADCS_SAFE_MODE_D", "MUT_COMM_LINK_BUDGET_D", "MUT_EPS_POWER_MODE_D",
                   "MUT_NAV_ORBIT_PROP_D", "MUT_NAV_ECLIPSE_PRED_D", "MUT_OBC_TASK_SCHED_D"],
    "t3_mid":     ["MUT_CDH_CMD_DISPATCH_D", "MUT_OBC_ERROR_HANDLER_D", "MUT_PAYLOAD_DATA_MGMT_D",
                   "MUT_PAYLOAD_COMPRESSION_D", "MUT_CDH_MEMORY_SCRUB_D", "MUT_NAV_GPS_PROC_D"],
    "t4_low":     ["MUT_EPS_SOLAR_PANEL_D", "MUT_EPS_BATTERY_CHARGE_D", "MUT_CDH_WATCHDOG_D",
                   "MUT_COMM_GROUND_CONTACT_D", "MUT_THERMAL_HEATER_D", "MUT_FDIR_REDUNDANCY_D"],
    "t5_lowest":  ["MUT_THERMAL_RADIATOR_D", "MUT_ADCS_WHEEL_DESAT_D", "MUT_PROP_THRUSTER_CTRL_D",
                   "MUT_THERMAL_LOUVER_D", "MUT_CDH_TIME_SYNC_D", "MUT_OBC_BOOT_MGR_D"],
}


def seeded_modules(macros: List[str]) -> List[str]:
    """MUT_ADCS_DETUMBLE_D -> adcs_detumble.c"""
    return [m[len("MUT_"):-len("_D")].lower() + ".c" for m in macros]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_timing() -> Dict[Tuple[str, int], float]:
    df = pd.read_csv(SHARED_TIMING)
    return {(str(r["module"]), int(r["test_idx"])): float(r["avg_time_ms"])
            for _, r in df.iterrows()}


def build_scenario(name: str, macros: List[str]) -> Path:
    """Configure + build a scenario build directory with the given mutant macros."""
    build_dir = ROOT / f"build_scn_{name}"
    subprocess.run(["cmake", "-S", str(ROOT), "-B", str(build_dir),
                    f"-DMUTANTS={';'.join(macros)}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["cmake", "--build", str(build_dir), "--config", "Debug"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return build_dir


def detect_faults(build_dir: Path) -> Dict[str, int]:
    """For each module, the first test index that fails (order-independent)."""
    import glob, os, re
    detection: Dict[str, int] = {}
    for exe in sorted(glob.glob(str(build_dir / "Debug" / "test_*.exe"))):
        module = os.path.basename(exe)[5:-4] + ".c"
        idx = 0
        while idx < 100:
            p = subprocess.run([exe, str(idx)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if p.returncode == 2:
                break
            if p.returncode == 1:
                detection[module] = idx
                break
            idx += 1
    return detection


def read_order(path: Path) -> List[Tuple[str, int]]:
    df = pd.read_csv(path)
    return [(str(r["module"]), int(r["test_idx"])) for _, r in df.iterrows()]


def diversified_module_order(cost_sorted: List[str], ratio=DIVERSIFY_RATIO) -> List[str]:
    """Weighted round-robin over cost terciles (high/mid/low, each cost-sorted).

    Instead of testing all high-cost modules first (strict greedy), draw
    `ratio` modules from each tier per cycle so low-cost modules are interspersed
    rather than starved to the tail -> bounded worst-case detection delay.
    """
    n = len(cost_sorted)
    t = max(1, n // 3)
    tiers = [cost_sorted[:t], cost_sorted[t:2 * t], cost_sorted[2 * t:]]
    ptr = [0, 0, 0]
    pattern: List[int] = []
    for tier_idx, cnt in enumerate(ratio):
        pattern += [tier_idx] * cnt
    out: List[str] = []
    pi = 0
    while len(out) < n:
        tier = pattern[pi % len(pattern)]
        pi += 1
        if ptr[tier] < len(tiers[tier]):
            out.append(tiers[tier][ptr[tier]])
            ptr[tier] += 1
    return out


def interleaved_test_order(order: List[Tuple[str, int]],
                           density_seq: List[str]) -> List[Tuple[str, int]]:
    """Geometrically widening test-level round-robin.

    Cycle c takes the next 2**c tests of every module (1, 2, 4, 8, ...),
    modules visited in time-density order (cost per ms of test time) within
    each cycle, so cheap high-value modules run first. The first cycle touches
    every module immediately (bounded worst-case detection delay regardless of
    fault placement); the widening cycles reach late-detecting tests without
    paying a full round-robin pass per test index.
    """
    by_module: Dict[str, List[Tuple[str, int]]] = {}
    for row in order:
        by_module.setdefault(row[0], []).append(row)
    out: List[Tuple[str, int]] = []
    lo = 0
    size = 1
    remaining = True
    while remaining:
        remaining = False
        for m in density_seq:
            chunk = by_module.get(m, [])[lo:lo + size]
            if chunk:
                out.extend(chunk)
                remaining = True
        lo += size
        size *= 2
    return out


def reorder_by_modules(order: List[Tuple[str, int]], module_seq: List[str]) -> List[Tuple[str, int]]:
    """Rebuild a test order by placing each module's test rows in module_seq order."""
    by_module: Dict[str, List[Tuple[str, int]]] = {}
    for row in order:
        by_module.setdefault(row[0], []).append(row)
    out: List[Tuple[str, int]] = []
    for m in module_seq:
        out.extend(by_module.get(m, []))
    return out


def compute_ttffd(order: List[Tuple[str, int]], detection: Dict[str, int],
                  timing: Dict[Tuple[str, int], float]) -> List[dict]:
    """Walk an ordering and record cumulative wall-clock time at first detection."""
    modules_in_order: List[str] = []
    seen = set()
    for module, _ in order:
        if module not in seen:
            seen.add(module)
            modules_in_order.append(module)

    cumulative_time = 0.0
    cumulative_idx = 0
    recorded: Dict[str, Tuple[float, int]] = {}
    for module, test_idx in order:
        cumulative_time += timing.get((module, test_idx), 0.0)
        if (module in detection and module not in recorded
                and test_idx == detection[module]):
            recorded[module] = (cumulative_time, cumulative_idx)
        cumulative_idx += 1

    total = cumulative_time
    rows = []
    for module in modules_in_order:
        if module in recorded:
            t, ci = recorded[module]
            rows.append(dict(module=module, detected=1, ttffd_time_ms=t,
                             test_order_idx=ci, detecting_test_idx=detection[module]))
        else:
            rows.append(dict(module=module, detected=0, ttffd_time_ms=total,
                             test_order_idx=-1, detecting_test_idx=-1))
    return rows


def baseline_mean_rows(order: List[Tuple[str, int]], detection: Dict[str, int],
                       timing: Dict[Tuple[str, int], float]) -> List[dict]:
    """Per-module detection averaged over N_BASELINE_PERMS random module orders.

    Each permutation shuffles the module sequence but keeps every module's tests
    contiguous and in test_idx order, i.e. an unbiased version of "walk the source
    files in whatever order they come".

    Averaging per module is exact rather than an approximation: every permutation
    runs the full suite, so the set of detected modules is identical across
    permutations and only positions/times differ. Both mean-TTFFD and APFD are
    linear in position/time, so the metric computed from these averaged rows equals
    the mean of the per-permutation metrics.
    """
    modules = sorted(dict.fromkeys(m for m, _ in order))
    rng = np.random.default_rng(BASELINE_SEED)
    acc: Dict[str, dict] = {}
    for _ in range(N_BASELINE_PERMS):
        seq = [str(m) for m in rng.permutation(modules)]
        for r in compute_ttffd(reorder_by_modules(order, seq), detection, timing):
            a = acc.setdefault(r["module"],
                               dict(module=r["module"], detected=r["detected"],
                                    ttffd_time_ms=0.0, test_order_idx=0.0,
                                    detecting_test_idx=r["detecting_test_idx"]))
            a["ttffd_time_ms"] += r["ttffd_time_ms"] / N_BASELINE_PERMS
            a["test_order_idx"] += r["test_order_idx"] / N_BASELINE_PERMS
    return list(acc.values())


def write_order(path: Path, order: List[Tuple[str, int]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "test_idx"])
        for module, test_idx in order:
            w.writerow([module, test_idx])


def write_fault_results(path: Path, baseline: List[dict], prioritized: List[dict],
                        diversified: List[dict], interleaved: List[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "strategy", "test_order_idx", "detected",
                    "ttffd_time_ms", "detecting_test_idx"])
        for strat, rows in (("baseline", baseline), ("prioritized", prioritized),
                            ("diversified", diversified), ("interleaved", interleaved)):
            for r in rows:
                # Baseline positions are means over N_BASELINE_PERMS -> fractional.
                w.writerow([r["module"], strat, f"{r['test_order_idx']:g}", r["detected"],
                            f"{r['ttffd_time_ms']:.3f}", r["detecting_test_idx"]])


def detection_latency(ttffd_ms: float, apfd_pct: float, t_suite_ms: float) -> float:
    """Mean time a fault stays undiscovered, in ms. Averages both metrics.

        latency = 0.5 * TTFFD                       (time-weighted estimator)
                + 0.5 * (1 - APFD/100) * T_suite    (position-weighted estimator)

    These are two ESTIMATORS OF THE SAME QUANTITY, not two different quantities, so
    they are averaged rather than summed. TTFFD as implemented is the mean over faults
    of each fault's detection time; (1 - APFD) is the mean normalised detection
    position, which times the suite duration is the same mean expressed in time units.
    Empirically TTFFD/T_suite and (1 - APFD/100) agree within 3% for every ordering and
    correlate at r = 0.976 over all 200 strategy-cells.

    Summing them (an earlier version of this function) double-counted and inflated every
    absolute figure by 2x. Ratios between orderings were unaffected, since the factor is
    common to all of them.

    Averaging keeps both metrics in the calculation and buys something real: TTFFD
    charges for unequal per-vector cost, APFD does not, so the mean of the two is less
    sensitive to either bias than either alone.
    """
    return 0.5 * (ttffd_ms + (1.0 - apfd_pct / 100.0) * t_suite_ms)


def wasted_project_time(ttffd_ms: float, apfd_pct: float, t_suite_ms: float,
                        analysis_free: bool, scale: float = 1.0) -> Tuple[float, float]:
    """Escape-cost model -> (detection latency, total wasted project time), both ms.

        W = ESCAPE_analysis * T_analysis     fault caught before building: cheapest
          + ESCAPE_compile  * T_compile      fault caught at build: needs a rebuild
          + ESCAPE_running  * latency        fault escapes into the campaign: worst

    Each term is a stage duration scaled by what recovering from a fault found at that
    stage costs the schedule. The running term dominates by construction, because that
    is where every logic fault in this model actually surfaces and because an aerospace
    campaign is measured in days.

    `scale` multiplies per-vector duration to move between the measured host-CPU regime
    and a real-time hardware-in-the-loop campaign. Only the running term scales: the
    analysis and compile bills are paid once per build regardless of how long the
    campaign takes. That asymmetry is precisely why prioritisation pays off at
    aerospace scale and cannot at 3 s.

    UNITS. The returned latency is a real duration and is bounded by the campaign. The
    returned total is NOT a duration -- multiplying by ESCAPE_running turns burned
    verification time into schedule impact (rework, re-verification, slip), so it
    legitimately exceeds the campaign length and must be labelled cost-equivalent
    hours, never hours. Report the latency when a wall-clock figure is wanted.

    Note a useful robustness property: once the campaign dominates, ESCAPE_running is a
    common factor in every ordering and cancels out of any ratio between them, so the
    percentage reductions do not depend on the multiplier's exact value.
    """
    latency = detection_latency(ttffd_ms, apfd_pct, t_suite_ms) * scale
    analysis = 0.0 if analysis_free else T_ANALYSIS_MS
    total = (ESCAPE["analysis"] * analysis
             + ESCAPE["compile"] * T_COMPILE_MS
             + ESCAPE["running"] * latency)
    return latency, total


def mean_ttffd(rows: List[dict]) -> float:
    det = [r["ttffd_time_ms"] for r in rows if r["detected"] == 1]
    return float(np.mean(det)) if det else 0.0


def apfd(rows: List[dict], n_tests: int) -> float:
    """Average Percentage of Faults Detected (position-based), as a percentage.

    APFD = 1 - (sum of first-detection positions) / (n*m) + 1/(2n)
    where n = total tests in the suite, m = number of detected faults.
    """
    positions = [r["test_order_idx"] + 1 for r in rows if r["detected"] == 1]
    m = len(positions)
    if m == 0 or n_tests == 0:
        return 0.0
    return 100.0 * (1.0 - (sum(positions) / (n_tests * m)) + (1.0 / (2 * n_tests)))


# ---------------------------------------------------------------------------
# Main sweep
# ---------------------------------------------------------------------------
def main() -> None:
    if not SHARED_TIMING.exists():
        raise SystemExit(f"Shared timing not found: {SHARED_TIMING}. Run scripts/benchmark_timing.py first.")
    timing = load_timing()
    t_suite = sum(timing.values())   # wall-clock to run the complete 269-vector suite
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Suite duration {t_suite:.0f} ms | analysis {T_ANALYSIS_MS:.0f} ms | "
          f"compile {T_COMPILE_MS:.0f} ms")

    # 1) Build each scenario once and compute its detection map.
    print("Building fault scenarios and computing detection maps...")
    detections: Dict[str, Dict[str, int]] = {}
    for scn, macros in SCENARIOS.items():
        bd = build_scenario(scn, macros)
        # Restrict the fault set to the 6 seeded modules. Decision negation is a
        # stronger mutation than the old operator swaps and fdir_fault_isolate alone
        # is called by 8 modules, so propagated failures are widespread -- and they
        # land at uncontrolled depths, which would undo the balanced depth profile.
        # Keeping only seeded faults also makes the tiers equal-sized (6 faults each).
        seeded = seeded_modules(macros)
        raw = detect_faults(bd)
        detections[scn] = {m: i for m, i in raw.items() if m in seeded}
        prof = sorted(detections[scn].values())
        print(f"  [{scn:5}] {len(detections[scn])}/6 seeded faults detected, "
              f"depth profile {prof} ({len(raw) - len(detections[scn])} propagated, excluded)")

    # 2) For each weighting x scenario, order tests and compute TTFFD from shared timing.
    summary_rows = []
    for wname, weights in WEIGHTINGS:
        for scn in SCENARIOS:
            sample = RESULTS / f"scg_{scn}_{wname.split('_')[0]}"
            sample.mkdir(parents=True, exist_ok=True)
            (sample / "config.yaml").write_text(
                yaml.safe_dump({"weights": weights}, sort_keys=False), encoding="utf-8")

            subprocess.run([PY, "scripts/compute_cost.py", "--output-dir", str(sample),
                            "--config", str(sample / "config.yaml")],
                           check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
            subprocess.run([PY, "scripts/list_tests.py", "--output-dir", str(sample)],
                           check=True, cwd=ROOT, stdout=subprocess.DEVNULL)

            prio_order = read_order(sample / "order_prioritized.csv")
            det = detections[scn]

            # Risk-diversified order: tercile weighted round-robin of the cost ranking.
            cost_sorted = [m for m in dict.fromkeys(x[0] for x in prio_order)]
            div_order = reorder_by_modules(prio_order, diversified_module_order(cost_sorted))
            write_order(sample / "order_diversified.csv", div_order)

            # Interleaved order: modules ranked by time-density (cost per ms of
            # mean test time), then test-level round-robin across cycles.
            prio_df = pd.read_csv(sample / "prioritized_modules.csv")
            cost_map = {str(r["module"]): float(r["cost"]) for _, r in prio_df.iterrows()}
            test_idxs: Dict[str, List[int]] = {}
            for m, ti in prio_order:
                test_idxs.setdefault(m, []).append(ti)
            mean_time = {m: float(np.mean([timing.get((m, ti), 0.0) for ti in idxs]))
                         for m, idxs in test_idxs.items()}
            density_seq = sorted(cost_sorted,
                                 key=lambda m: cost_map.get(m, 0.0) / max(mean_time[m], 1e-9),
                                 reverse=True)
            int_order = interleaved_test_order(prio_order, density_seq)
            write_order(sample / "order_interleaved.csv", int_order)

            base_rows = baseline_mean_rows(prio_order, det, timing)
            prio_rows = compute_ttffd(prio_order, det, timing)
            div_rows = compute_ttffd(div_order, det, timing)
            int_rows = compute_ttffd(int_order, det, timing)
            write_fault_results(sample / "fault_results.csv", base_rows, prio_rows,
                                div_rows, int_rows)

            n_tests = len(prio_order)
            b = mean_ttffd(base_rows)
            p = mean_ttffd(prio_rows)
            d = mean_ttffd(div_rows)
            it = mean_ttffd(int_rows)
            apfd_b = apfd(base_rows, n_tests)
            apfd_p = apfd(prio_rows, n_tests)
            apfd_d = apfd(div_rows, n_tests)
            apfd_i = apfd(int_rows, n_tests)
            # Wasted project time for all four orderings, plus the reduction each
            # achieves against strict cost-sort (the published prioritized framework,
            # which is the reference series in the figures).
            k = CAMPAIGN_MS / t_suite      # host-CPU regime -> real-time HIL campaign
            waste = {}
            for tag, tt, ap in (("baseline", b, apfd_b), ("prioritized", p, apfd_p),
                                ("diversified", d, apfd_d), ("interleaved", it, apfd_i)):
                free = tag in ANALYSIS_FREE
                lat, w_ms = wasted_project_time(tt, ap, t_suite, free)
                lat_c, w_camp = wasted_project_time(tt, ap, t_suite, free, scale=k)
                waste[f"latency_ms_{tag}"] = lat
                waste[f"wpt_ms_{tag}"] = w_ms
                # Real wall-clock hours of the campaign spent with faults undetected.
                # Bounded by CAMPAIGN_HOURS; this is the defensible duration figure.
                waste[f"latency_h_{tag}"] = lat_c / 3.6e6
                # Schedule impact in COST-EQUIVALENT hours (latency x escape multiplier).
                # Not a duration: exceeds the campaign by design.
                waste[f"wpt_h_{tag}"] = w_camp / 3.6e6
                waste[f"wpt_literal_ms_{tag}"] = (
                    W_LITERAL["analysis"] * (0.0 if free else T_ANALYSIS_MS)
                    + W_LITERAL["compile"] * T_COMPILE_MS
                    + W_LITERAL["running"] * tt)
            for form in ("latency_ms", "latency_h", "wpt_ms", "wpt_h", "wpt_literal_ms"):
                ref = waste[f"{form}_baseline"]
                for tag, short in (("prioritized", "strict"), ("diversified", "div"),
                                   ("interleaved", "int")):
                    waste[f"{form}_{short}_red_pct"] = (
                        100.0 * (ref - waste[f"{form}_{tag}"]) / ref if ref > 0 else 0.0)

            summary_rows.append(dict(
                scenario=scn, weighting=wname,
                baseline_ttffd_ms=b, prioritized_ttffd_ms=p, diversified_ttffd_ms=d,
                interleaved_ttffd_ms=it,
                ttffd_improvement_pct=(100.0 * (b - p) / b if b > 0 else 0.0),
                ttffd_improvement_div_pct=(100.0 * (b - d) / b if b > 0 else 0.0),
                ttffd_improvement_int_pct=(100.0 * (b - it) / b if b > 0 else 0.0),
                apfd_baseline=apfd_b, apfd_prioritized=apfd_p, apfd_diversified=apfd_d,
                apfd_interleaved=apfd_i,
                apfd_delta_pp=apfd_p - apfd_b, apfd_div_delta_pp=apfd_d - apfd_b,
                apfd_int_delta_pp=apfd_i - apfd_b,
                # Relative % change, the form the MECO paper reports for APFD.
                apfd_div_improvement_pct=(100.0 * (apfd_d - apfd_b) / apfd_b if apfd_b > 0 else 0.0),
                apfd_int_improvement_pct=(100.0 * (apfd_i - apfd_b) / apfd_b if apfd_b > 0 else 0.0),
                detected=sum(r["detected"] for r in prio_rows),
                t_suite_ms=t_suite,   # provenance: lets --figures-only rescale
                **waste))
            print(f"  {scn:5} {wname:16} TTFFD strict={100.0*(b-p)/b:6.1f}% "
                  f"divers={100.0*(b-d)/b:6.1f}% interl={100.0*(b-it)/b:6.1f}%  |  "
                  f"APFD strict={apfd_p-apfd_b:+5.1f} divers={apfd_d-apfd_b:+5.1f} "
                  f"interl={apfd_i-apfd_b:+5.1f}pp")

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(OUT_DIR / "summary.csv", index=False)
    print(f"\nWrote {OUT_DIR / 'summary.csv'}")
    make_figures(summary)


def backfill_latency_hours(summary: pd.DataFrame) -> pd.DataFrame:
    """Derive the latency_h_* columns if the summary predates them.

    They are a pure unit conversion of latency_ms_* onto the campaign scale, so an
    older sweep can be replotted without being re-run. The reduction percentages are
    scale-invariant and carry over unchanged.
    """
    if "latency_h_baseline" in summary.columns:
        return summary
    k = CAMPAIGN_MS / float(summary["t_suite_ms"].iloc[0]) / 3.6e6
    for tag in ("baseline", "prioritized", "diversified", "interleaved"):
        summary[f"latency_h_{tag}"] = summary[f"latency_ms_{tag}"] * k
    for sh in ("strict", "div", "int"):
        summary[f"latency_h_{sh}_red_pct"] = summary[f"latency_ms_{sh}_red_pct"]
    print("  (derived latency_h_* columns for this older summary)")
    return summary


def make_figures(summary: pd.DataFrame) -> None:
    summary = backfill_latency_hours(summary)
    # Reuse the exact IEEE paper styling (rcParams, palette, sizing, PDF+SVG saver)
    # from analysis/generate_paper_figures.py. Importing it applies the rcParams.
    sys.path.insert(0, str(ROOT))
    from analysis.generate_paper_figures import (
        set_size, save_figure, IEEE_TEXT_WIDTH_PT, IEEE_COLUMN_WIDTH_PT)

    # Clear any stale figures from earlier runs.
    for old in OUT_DIR.glob("fig_*"):
        old.unlink()

    import matplotlib.patches as mpatches
    scen_order = list(SCENARIOS.keys())
    # Print-safe sequential ramp for the ORDERED tiers T1..T5: one hue,
    # dark -> light, so the order survives grayscale printing.
    _grad = ["#084594", "#2171B5", "#4292C6", "#6BAED6", "#9ECAE1"]
    scen_color = {s: _grad[i % len(_grad)] for i, s in enumerate(scen_order)}
    scen_short = {s: s.split("_")[0].upper() for s in scen_order}
    ns_scn = len(scen_order)
    weights = [w for w, _ in WEIGHTINGS]
    wlabels = [w.split("_")[0].upper() for w in weights]
    tier_ticks = ["T1\nhighest", "T2", "T3", "T4", "T5\nlowest"]
    # Paper-style comparison (MECO Fig. 2/3): absolute metric values with the
    # random-order baseline as the reference bar. Baseline is neutral gray and
    # carries no label; the two strategies carry their improvement over it.
    SERIES_ABS = [("Baseline (random order)", "#C9C9C9", ""),
                  ("Risk-diversified", "#E69F00", "//"),
                  ("Time-density interleaved", "#009E73", "..")]
    legend_abs = [mpatches.Patch(facecolor=c, hatch=h, edgecolor="#222222",
                                 linewidth=0.5, label=lbl)
                  for lbl, c, h in SERIES_ABS]
    GOOD, BAD = "#1A7F37", "#B42318"

    # IEEE conference figure widths: single column 3.5in (252pt), two column
    # 7.16in (516pt). Emit every figure at both so either layout can drop it in
    # without LaTeX scaling. 6pt is the IEEE minimum legible size, so no in-figure
    # text falls below it.
    WIDTHS = [("1col", IEEE_COLUMN_WIDTH_PT), ("2col", IEEE_TEXT_WIDTH_PT)]
    LABEL_FS = 6

    def draw_bars(fig, ax, key, groups, glabels, xlabel, abs_cols, imp_cols, ylabel,
                  fname, tick_fs=7, rot=0, label_rot=0, lift=True, ylim_top=None,
                  legend=True):
        """Paper-style bars drawn into a caller-supplied axes.

        Bar height is the metric itself (not a delta), so the baseline is visible as
        the reference. Only the two strategy bars are annotated, with their percent
        improvement over that group's baseline. Taking `ax` as an argument lets the
        same code fill either a standalone figure or one cell of the combined grid.
        """
        x = np.arange(len(groups)); width = 0.29
        labels = []          # (xpos, bar_top, text, color) drawn after ylim is known
        bar_geom = []        # (left, right, height) of every bar, in data coords
        peak = 0.0           # tallest bar overall, baseline included
        for k, (col, (_, c, h)) in enumerate(zip(abs_cols, SERIES_ABS)):
            off = (k - (len(abs_cols) - 1) / 2) * width
            vals = [summary[summary[key] == g][col].mean() for g in groups]
            ax.bar(x + off, vals, width, color=c, hatch=h, edgecolor="black",
                   linewidth=0.5)
            bar_geom += [(xi - width / 2, xi + width / 2, v)
                         for xi, v in zip(x + off, vals)]
            peak = max(peak, max(vals))
            if k == 0:
                continue     # baseline is the reference: no improvement label
            imps = [summary[summary[key] == g][imp_cols[k - 1]].mean() for g in groups]
            for xi, v, imp in zip(x + off, vals, imps):
                labels.append((xi, v, f"{imp:+.1f}%", GOOD if imp >= 0 else BAD))
        ax.set_ylabel(ylabel); ax.set_xlabel(xlabel)
        if SHOW_FIG_TITLES:
            ax.set_title(title, pad=22)
        ax.set_xticks(x); ax.set_xticklabels(glabels, fontsize=tick_fs, rotation=rot,
                                             ha="right" if rot else "center")
        # ylim_top pins the axis to a meaningful bound -- for the wasted-time
        # figures that is the full campaign length, so the bars are read as a
        # fraction of the campaign rather than against a floating maximum.
        ax.set_ylim(0, ylim_top if ylim_top else peak * (1.30 if label_rot else 1.22))
        pad = 0.02 * peak
        rend = fig.canvas.get_renderer()

        def place(fs):
            """Draw the labels at their own bar tops, then lift each clear of any bar.

            Each percentage stays with the bar it describes. A label above a SHORT bar
            can still reach sideways over a taller neighbour, so its real rendered box
            is measured and it is raised above the tallest bar its x-range crosses.
            """
            for t in [t for t in list(ax.texts) if getattr(t, "_pct", False)]:
                t.remove()
            # An upright label centred on its bar sits on the bar's top edge and its
            # hatching. Nudge rotated labels slightly right of centre -- just enough to
            # clear the edge, not far enough to detach the label from its bar.
            # Horizontal labels stay centred, where they read best.
            # The nudge exists to lift a label off its bar top edge; with lift=False
            # the label must stay strictly inside its own bar column, or it reaches
            # into the neighbour and can land on a taller bar there.
            dx = (width * 0.22) if (label_rot and lift) else 0.0
            ts = []
            for xi, v, txt, col in labels:
                t = ax.text(xi + dx, v + pad, txt, ha="center", va="bottom", fontsize=fs,
                            fontweight="bold", color=col, rotation=label_rot)
                t._pct = True
                ts.append(t)
            fig.canvas.draw()
            # lift=False keeps every label at the end of its OWN bar, which is what the
            # APFD figures want. Safe there because those labels are rotated upright and
            # so stay inside their bar's own column; the self-check below still catches
            # it if a layout ever breaks that assumption.
            if lift:
                inv = ax.transData.inverted()
                for t, (xi, v, _, _) in zip(ts, labels):
                    bb = t.get_window_extent(rend)
                    x0 = inv.transform((bb.x0, bb.y0))[0]
                    x1 = inv.transform((bb.x1, bb.y1))[0]
                    crossed = [hh for lo, hi, hh in bar_geom if x1 > lo and x0 < hi]
                    t.set_y(max([v] + crossed) + pad)
                fig.canvas.draw()
            return ts

        # Dense layouts (10 weight configurations) crowd neighbouring percentages into
        # each other. Shrink the type until no two label boxes touch -- the figure
        # width is fixed by the IEEE column, so the label is what has to give.
        fs = LABEL_FS
        while True:
            texts = place(fs)
            bx = [t.get_window_extent(rend) for t in texts]
            touching = any(bx[i].overlaps(bx[j])
                           for i in range(len(bx)) for j in range(i + 1, len(bx)))
            if not lift:
                # Without the clearance lift a label stays at its own bar's end, so it
                # has to be narrow enough to live inside that bar's column. Shrinking on
                # bar overlap too is what buys that, instead of moving the label away.
                touching = touching or any(t.get_window_extent(rend).overlaps(
                    p.get_window_extent(rend)) for t in texts for p in ax.patches)
            if not touching or fs <= 3.5:
                break
            fs -= 0.5
        if not touching and fs < LABEL_FS:
            print(f"  [info] {fname}: labels set at {fs} pt to fit")
        if touching:
            print(f"  [WARN] {fname}: labels still touch at minimum font size")
        # Lifting can push a label past the top of the axes; grow until it fits.
        for _ in range(0 if ylim_top else 4):
            fig.canvas.draw()
            inv = ax.transData.inverted()
            top = max(inv.transform((b.x1, b.y1))[1]
                      for b in (t.get_window_extent(rend) for t in texts))
            if top + pad <= ax.get_ylim()[1]:
                break
            ax.set_ylim(0, top + pad)
        # Self-check: after placement no label may intersect any bar. Cheap, and it
        # turns a silent layout regression into a visible warning.
        fig.canvas.draw()
        bars = [pp for pp in ax.patches]
        clash = sum(1 for t in texts for b in bars
                    if t.get_window_extent(rend).overlaps(b.get_window_extent(rend)))
        if clash:
            print(f"  [WARN] {fname}: {clash} label/bar overlap(s) remain")
        if legend:
            ax.legend(handles=legend_abs, loc="lower center", bbox_to_anchor=(0.5, 1.0),
                      ncol=len(SERIES_ABS), fontsize=6, frameon=False, columnspacing=1.2,
                      handlelength=1.4, handletextpad=0.4)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    def paper_bar(key, groups, glabels, xlabel, abs_cols, imp_cols, ylabel, title,
                  fname, width_pt, aspect, tick_fs=7, rot=0, label_rot=0, lift=True,
                  ylim_top=None):
        """Standalone single-panel version of draw_bars."""
        fig, ax = plt.subplots(figsize=set_size(width_pt, aspect_ratio=aspect))
        draw_bars(fig, ax, key, groups, glabels, xlabel, abs_cols, imp_cols, ylabel,
                  fname, tick_fs=tick_fs, rot=rot, label_rot=label_rot, lift=lift,
                  ylim_top=ylim_top, legend=True)
        if SHOW_FIG_TITLES:
            ax.set_title(title, pad=22)
        plt.tight_layout(); save_figure(fig, OUT_DIR / fname); plt.close(fig)

    def combined_six(fname, width_pt):
        """All six result panels on one page as (a)-(f), every panel the same size.

        Rows are the three metrics, columns are the two groupings, so reading across a
        row compares tier against weighting for one metric and reading down a column
        compares metrics under one grouping. A single shared legend replaces six.
        """
        fig, axes = plt.subplots(3, 2, figsize=set_size(width_pt, aspect_ratio=1.08))
        wide = dict(tick_fs=5, rot=45, label_rot=90)     # 10 weight configurations
        narrow = dict(tick_fs=6, label_rot=90)           # 5 fault tiers
        panels = [
            ("scenario", scen_order, tier_ticks, "Fault placement (module cost tier)",
             TTFFD_ABS, TTFFD_IMP, "Mean TTFFD (ms)", narrow),
            ("weighting", weights, wlabels, "Weight Configuration",
             TTFFD_ABS, TTFFD_IMP, "Mean TTFFD (ms)", wide),
            ("scenario", scen_order, tier_ticks, "Fault placement (module cost tier)",
             APFD_ABS, APFD_IMP, "APFD (%)", dict(narrow, lift=False)),
            ("weighting", weights, wlabels, "Weight Configuration",
             APFD_ABS, APFD_IMP, "APFD (%)", dict(wide, lift=False)),
            ("scenario", scen_order, tier_ticks, "Fault placement (module cost tier)",
             WPT_ABS, WPT_IMP, "Wasted Project Time (h)", dict(narrow, ylim_top=120)),
            ("weighting", weights, wlabels, "Weight Configuration",
             WPT_ABS, WPT_IMP, "Wasted Project Time (h)", dict(wide, ylim_top=100)),
        ]
        for i, (key, groups, glabels, xlab, abs_c, imp_c, ylab, kw) in enumerate(panels):
            ax = axes[i // 2][i % 2]
            tag = chr(ord("a") + i)
            draw_bars(fig, ax, key, groups, glabels, xlab, abs_c, imp_c, ylab,
                      f"{fname}({tag})", legend=False, **kw)
            ax.set_xlabel(xlab, fontsize=7)
            ax.set_ylabel(ylab, fontsize=7)
            ax.tick_params(axis="y", labelsize=6)
            ax.text(-0.02, 1.06, f"({tag})", transform=ax.transAxes, fontsize=8,
                    fontweight="bold", va="bottom", ha="right")
        fig.legend(handles=legend_abs, loc="upper center", ncol=len(SERIES_ABS),
                   fontsize=6.5, frameon=False, columnspacing=1.6,
                   handlelength=1.6, handletextpad=0.4, bbox_to_anchor=(0.5, 1.0))
        fig.tight_layout(rect=(0, 0, 1, 0.965))
        save_figure(fig, OUT_DIR / fname); plt.close(fig)

    def paired_box(cols, ylabel, title, fname, width_pt, aspect):
        """Distribution across the 10 weightings: strategies per tier."""
        fig, ax = plt.subplots(figsize=set_size(width_pt, aspect_ratio=aspect))
        x = np.arange(ns_scn); width = 0.26
        for k, (col, (_, c, h)) in enumerate(zip(cols, SERIES_ABS)):
            off = (k - (len(cols) - 1) / 2) * width
            data = [summary[summary.scenario == s][col].values for s in scen_order]
            bp = ax.boxplot(data, positions=x + off, widths=width * 0.9, patch_artist=True,
                            medianprops=dict(color="black", linewidth=0.8),
                            flierprops=dict(marker="o", markersize=2, alpha=0.5))
            for patch in bp["boxes"]:
                patch.set_facecolor(c); patch.set_hatch(h)
                patch.set_edgecolor("black"); patch.set_linewidth(0.5)
        ax.set_ylabel(ylabel); ax.set_xlabel("Fault placement (module cost tier)")
        if SHOW_FIG_TITLES:
            ax.set_title(title, pad=22)
        ax.set_xticks(x); ax.set_xticklabels([scen_short[s] for s in scen_order], fontsize=8)
        # Legend as a horizontal strip outside the axes (below the title, above the
        # data), so it never overlaps the boxes.
        ax.legend(handles=legend_abs, loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=len(SERIES_ABS), fontsize=6, frameon=False, columnspacing=1.2,
                  handlelength=1.4, handletextpad=0.4)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, OUT_DIR / fname); plt.close(fig)

    def grouped_bar(col, ylabel, title, fname, width_pt, aspect):
        """Weighting robustness (strict cost-sort): per weighting, one bar per tier."""
        fig, ax = plt.subplots(figsize=set_size(width_pt, aspect_ratio=aspect))
        x = np.arange(len(weights)); width = 0.8 / ns_scn
        for i, scn in enumerate(scen_order):
            vals = [summary[(summary.scenario == scn) & (summary.weighting == w)][col].values[0]
                    for w in weights]
            ax.bar(x + (i - (ns_scn - 1) / 2) * width, vals, width, label=scen_short[scn],
                   color=scen_color[scn], edgecolor="#333333", linewidth=0.4)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_ylabel(ylabel); ax.set_xlabel("Weight Configuration")
        if SHOW_FIG_TITLES:
            ax.set_title(title, pad=22)
        ax.set_xticks(x); ax.set_xticklabels(wlabels, rotation=45, ha="right", fontsize=7)
        # Legend as a horizontal strip outside the axes (below the title, above the
        # data), so it never overlaps the bars.
        ax.legend(title="Cost tier", loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=ns_scn, fontsize=6, frameon=False, columnspacing=1.0,
                  handlelength=1.2, handletextpad=0.4)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, OUT_DIR / fname); plt.close(fig)

    def timing_repeats_box(fname, width_pt, aspect):
        """Distribution of the 1000 timing repeats behind every per-vector mean.

        The experiment reports a mean over 1000 repeats per test vector; this shows the
        spread those means summarise. Two questions are answered at once: whether the
        mean is a trustworthy summary (within-module spread), and whether per-vector
        execution time is genuinely separable across modules -- which is the premise the
        time-density ordering rests on. If the boxes overlapped completely, time would
        carry no ordering signal and the strategy would reduce to a positional one.
        """
        raw = pd.read_csv(RAW_TIMING)
        raw["mod"] = raw["module"].str.replace(".c", "", regex=False)
        order = (raw.groupby("mod").time_ms.median().sort_values().index.tolist())
        data = [raw.loc[raw["mod"] == m, "time_ms"].values for m in order]
        fig, ax = plt.subplots(figsize=set_size(width_pt, aspect_ratio=aspect))
        bp = ax.boxplot(data, positions=np.arange(len(order)), widths=0.62,
                        patch_artist=True, medianprops=dict(color="black", linewidth=0.8),
                        flierprops=dict(marker=".", markersize=1.2, alpha=0.18,
                                        markeredgecolor="none", markerfacecolor="#444444"),
                        whiskerprops=dict(linewidth=0.5), capprops=dict(linewidth=0.5))
        for patch in bp["boxes"]:
            patch.set_facecolor("#6BAED6"); patch.set_edgecolor("black")
            patch.set_linewidth(0.5)
        n_rep = int(raw.groupby(["module", "test_idx"]).size().median())
        ax.set_ylabel("Per-execution wall-clock (ms)")
        ax.set_xlabel("Module (ordered by median execution time)")
        if SHOW_FIG_TITLES:
            ax.set_title(f"Distribution of the {n_rep} Timing Repeats per Test Vector", pad=12)
        ax.set_xticks(np.arange(len(order)))
        ax.set_xticklabels(order, rotation=90, fontsize=5)
        # Rare OS-scheduling outliers stretch the axis and squash the informative
        # region, so cap it just above the tallest whisker and say how many points
        # that hides rather than silently dropping them.
        top = max(w.get_ydata().max() for w in bp["whiskers"]) * 1.10
        clipped = int((raw.time_ms > top).sum())
        ax.set_ylim(0, top)
        if clipped:
            ax.annotate(f"{clipped} of {len(raw):,} repeats ({100*clipped/len(raw):.2f}%) "
                        f"lie above the axis", xy=(0.995, 0.965), xycoords="axes fraction",
                        ha="right", va="top", fontsize=5.5, color="#555555")
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, OUT_DIR / fname); plt.close(fig)

    def waste_decomposition(fname, width_pt, aspect):
        """Where the wasted time actually goes, per ordering, averaged over all 50 cells.

        Fixed phases are drawn in neutral greys and the two ordering-dependent terms in
        the strategy palette, so the share an ordering can actually influence is legible
        at a glance. This is the argument for scoring the variable part rather than a
        weighted sum dominated by the compile constant.
        """
        strat = [("Random order", "baseline"), ("Strict cost-sort", "prioritized"),
                 ("Risk-diversified", "diversified"), ("Time-density\ninterleaved", "interleaved")]
        parts = [("Pipeline (analysis + build)", "#ABABAB"),
                 ("Escape cost: TTFFD (first signal)", "#E69F00"),
                 ("Escape cost: residual latency (APFD)", "#009E73")]
        fig, ax = plt.subplots(figsize=set_size(width_pt, aspect_ratio=aspect))
        x = np.arange(len(strat))
        t_suite = float(summary["t_suite_ms"].iloc[0])
        k = CAMPAIGN_MS / t_suite
        H = 3.6e6                       # ms -> hours
        vals = []
        for _, tag in strat:
            an = 0.0 if tag in ANALYSIS_FREE else T_ANALYSIS_MS
            tt = summary[f"{tag}_ttffd_ms"].mean()
            resid = (1.0 - summary[f"apfd_{tag}"].mean() / 100.0) * t_suite
            vals.append([(ESCAPE["analysis"] * an + ESCAPE["compile"] * T_COMPILE_MS) / H,
                         ESCAPE["running"] * tt * k / H,
                         ESCAPE["running"] * resid * k / H])
        bottom = np.zeros(len(strat))
        for i, (lbl, c) in enumerate(parts):
            h = np.array([v[i] for v in vals])
            ax.bar(x, h, 0.6, bottom=bottom, color=c, edgecolor="black",
                   linewidth=0.5, label=lbl)
            bottom += h
        for xi, tot in zip(x, bottom):
            ax.text(xi, tot + 0.012 * bottom.max(), f"{tot:,.0f} h", ha="center",
                    va="bottom", fontsize=LABEL_FS, fontweight="bold")
        ax.set_ylabel("Schedule cost (cost-equivalent h)")
        if SHOW_FIG_TITLES:
            ax.set_title(f"Where the Schedule Cost Goes ({CAMPAIGN_HOURS:.0f} h campaign)", pad=26)
        ax.set_xticks(x); ax.set_xticklabels([s for s, _ in strat], fontsize=6.5)
        ax.set_ylim(0, bottom.max() * 1.10)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=5.5,
                  frameon=False, columnspacing=1.0, handlelength=1.2, handletextpad=0.4)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, OUT_DIR / fname); plt.close(fig)

    # Absolute metric columns in SERIES_ABS order. The random-order baseline is the
    # reference series: it carries no label, and the other two are scored against it.
    TTFFD_ABS = ["baseline_ttffd_ms", "diversified_ttffd_ms", "interleaved_ttffd_ms"]
    TTFFD_IMP = ["ttffd_improvement_div_pct", "ttffd_improvement_int_pct"]
    APFD_ABS = ["apfd_baseline", "apfd_diversified", "apfd_interleaved"]
    APFD_IMP = ["apfd_div_improvement_pct", "apfd_int_improvement_pct"]
    # MAIN METRIC: real campaign hours spent with faults undetected. A genuine
    # duration, bounded by CAMPAIGN_HOURS. The escape-weighted schedule cost
    # (wpt_h_*) is plotted separately and labelled cost-equivalent hours.
    WPT_ABS = ["latency_h_baseline", "latency_h_diversified", "latency_h_interleaved"]
    WPT_IMP = ["latency_h_div_red_pct", "latency_h_int_red_pct"]
    COST_ABS = ["wpt_h_baseline", "wpt_h_diversified", "wpt_h_interleaved"]
    COST_IMP = ["wpt_h_div_red_pct", "wpt_h_int_red_pct"]
    # The requested 0.15/0.35/0.50 form at measured scale, for side-by-side comparison.
    WPTL_ABS = ["wpt_literal_ms_baseline", "wpt_literal_ms_diversified",
                "wpt_literal_ms_interleaved"]
    WPTL_IMP = ["wpt_literal_ms_div_red_pct", "wpt_literal_ms_int_red_pct"]
    # Narrow single-column plots are taller (aspect closer to 1); wide two-column
    # plots are shorter.
    for tag, wpt in WIDTHS:
        pa = 0.80 if tag == "1col" else 0.50   # paired bar/box aspect
        ga = 0.90 if tag == "1col" else 0.42   # grouped bar aspect
        # Only the 5-group 2col layout has bar columns wide enough for horizontal
        # value labels; everything narrower stands them upright.
        glr = 90 if tag == "1col" else 0
        # Headline: baseline vs the two strategies across the 5 fault cost-tiers.
        paper_bar("scenario", scen_order, tier_ticks,
                  "Fault placement (module cost tier)", TTFFD_ABS, TTFFD_IMP,
                  "Mean TTFFD (ms)", "TTFFD by Strategy across Fault Cost Tiers",
                  f"fig_gradient_ttffd_{tag}", wpt, pa, label_rot=glr)
        paper_bar("scenario", scen_order, tier_ticks,
                  "Fault placement (module cost tier)", APFD_ABS, APFD_IMP,
                  "APFD (%)", "APFD by Strategy across Fault Cost Tiers",
                  f"fig_gradient_apfd_{tag}", wpt, pa, label_rot=90, lift=False)
        # MAIN METRIC: wasted project time (developer wait, ms).
        paper_bar("scenario", scen_order, tier_ticks,
                  "Fault placement (module cost tier)", WPT_ABS, WPT_IMP,
                  "Wasted Project Time (h)",
                  f"Wasted Project Time across Fault Cost Tiers",
                  f"fig_wasted_tier_{tag}", wpt, pa, label_rot=glr, ylim_top=120)
        paper_bar("weighting", weights, wlabels, "Weight Configuration",
                  WPT_ABS, WPT_IMP, "Wasted Project Time (h)",
                  "Wasted Project Time by Weighting",
                  f"fig_wasted_weighting_{tag}", wpt, ga, tick_fs=6, rot=45, label_rot=90, ylim_top=100)
        # Escape-weighted schedule impact. Deliberately labelled cost-equivalent
        # hours: multiplying by the escape factor makes it exceed the campaign.
        paper_bar("scenario", scen_order, tier_ticks,
                  "Fault placement (module cost tier)", COST_ABS, COST_IMP,
                  "Schedule cost (cost-equivalent h)",
                  "Schedule Impact of Late Detection across Fault Cost Tiers",
                  f"fig_wasted_schedulecost_{tag}", wpt, pa, label_rot=glr)
        # Same quantity under the requested 0.15/0.35/0.50 weighted form, so the
        # dilution caused by the two constant phases is visible side by side.
        paper_bar("scenario", scen_order, tier_ticks,
                  "Fault placement (module cost tier)", WPTL_ABS, WPTL_IMP,
                  "Weighted wasted time (ms)",
                  "Wasted Project Time, 0.15/0.35/0.50 Weighted Form",
                  f"fig_wasted_weightedform_{tag}", wpt, pa, label_rot=glr)
        waste_decomposition(f"fig_wasted_breakdown_{tag}", wpt, pa)
        # Six panels only make sense across the full text width; at single-column
        # each panel is 1.75 in and the labels cannot be made to fit.
        if tag == "2col":
            combined_six("fig_all_results", wpt)
        if RAW_TIMING.exists():
            timing_repeats_box(f"fig_timing_repeats_{tag}", wpt,
                               0.95 if tag == "1col" else 0.46)
        # Distribution of the absolute metric across the 10 weightings.
        paired_box(TTFFD_ABS, "Mean TTFFD (ms)",
                   "TTFFD Distribution by Cost Tier",
                   f"fig_by_scenario_ttffd_{tag}", wpt, pa)
        paired_box(APFD_ABS, "APFD (%)",
                   "APFD Distribution by Cost Tier",
                   f"fig_by_scenario_apfd_{tag}", wpt, pa)
        # Weighting robustness: baseline vs the two strategies per weight config.
        paper_bar("weighting", weights, wlabels, "Weight Configuration",
                  TTFFD_ABS, TTFFD_IMP, "Mean TTFFD (ms)",
                  "TTFFD by Weighting", f"fig_by_weighting_ttffd_{tag}", wpt, ga,
                  tick_fs=6, rot=45, label_rot=90)
        paper_bar("weighting", weights, wlabels, "Weight Configuration",
                  APFD_ABS, APFD_IMP, "APFD (%)",
                  "APFD by Weighting", f"fig_by_weighting_apfd_{tag}", wpt, ga,
                  tick_fs=6, rot=45, label_rot=90, lift=False)
        # Weighting robustness of the interleaved ordering (density order shifts with weights).
        grouped_bar("ttffd_improvement_int_pct", "TTFFD Improvement (%)",
                    "TTFFD by Weighting (time-density interleaved)",
                    f"fig_by_weighting_ttffd_int_{tag}", wpt, ga)
        grouped_bar("apfd_int_delta_pp", "APFD Gain (pp)",
                    "APFD by Weighting (time-density interleaved)",
                    f"fig_by_weighting_apfd_int_{tag}", wpt, ga)
    print(f"Wrote paper-styled figures (strict / diversified / interleaved, "
          f"1col + 2col, PDF + SVG) to {OUT_DIR}")



if __name__ == "__main__":
    if "--figures-only" in sys.argv:
        # --summary <path> rebuilds the figures from a specific recorded sweep rather
        # than whatever the last run left in summary.csv. The IAC paper's numbers come
        # from summary_gcov.csv, so its figures must be built from that file.
        src = OUT_DIR / "summary.csv"
        if "--summary" in sys.argv:
            src = Path(sys.argv[sys.argv.index("--summary") + 1])
        print(f"Figures from {src}")
        make_figures(pd.read_csv(src))
    else:
        main()

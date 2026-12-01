"""Run tests with hardcoded mutants and measure fault detection rates.

This script works with the hardcoded mutant approach where:
- Each source file contains a hardcoded mutant (decision = decision_mutant)
- Tests expect original logic behavior
- Test failure indicates mutant detection (fault detected)

Two-phase approach for accurate wall-clock TTFFD:
  Phase 1: Benchmark each unique test binary N times to get stable avg execution times.
  Phase 2: Walk each ordering, sum per-test avg times to compute TTFFD in real time.

Output:
- test_timing.csv: Per-test average execution times (from N iterations)
- fault_results.csv: Per-module detection results with ttffd_time_ms
- fault_summary.csv: Summary statistics by strategy and module

Usage:
    python scripts/run_fault_injection.py --output-dir results/sample_10
    python scripts/run_fault_injection.py --output-dir results/sample_10 --iterations 10000
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


ROOT = Path(".")
BUILD_DIR = ROOT / "build"
SRC_DIR = ROOT / "src"


def get_module_binaries() -> Dict[str, str]:
    """Dynamically get all logic modules from src/ directory."""
    binaries = {}
    if SRC_DIR.exists():
        for src_file in sorted(SRC_DIR.glob("*.c")):
            module_name = src_file.name  # e.g., "eps_power_mode.c"
            test_binary = "test_" + src_file.stem  # e.g., "test_eps_power_mode"
            if os.name == 'nt':
                test_binary += ".exe"
            binaries[module_name] = test_binary
    return binaries


MODULE_BINARIES: Dict[str, str] = get_module_binaries()


@dataclass
class FaultDetectionResult:
    """Result of running a module's tests to detect its hardcoded mutant."""
    
    module: str
    strategy: str  # "baseline" or "prioritized"
    test_order_idx: int  # at which test index fault was detected (-1 if not detected)
    detected: bool
    ttffd_time_ms: float  # cumulative wall-clock time at first detection (avg over N runs)
    detecting_test_idx: int  # which test_idx within the module caught the fault


def read_test_order(order_path: Path) -> pd.DataFrame:
    """Read test order CSV."""
    return pd.read_csv(order_path)


def get_modules_in_order(order_df: pd.DataFrame) -> List[str]:
    """Get unique modules in the order they appear in the test order."""
    seen = set()
    modules = []
    for module in order_df["module"]:
        if module not in seen:
            seen.add(module)
            modules.append(module)
    return modules


def resolve_binary_path(binary_name: str) -> Path | None:
    """Resolve the path to a test binary, checking Debug/ on Windows."""
    binary_path = BUILD_DIR / binary_name
    if os.name == 'nt':
        debug_path = BUILD_DIR / "Debug" / binary_name
        if debug_path.exists():
            binary_path = debug_path
    if not binary_path.exists():
        return None
    return binary_path


def benchmark_all_tests(
    order_dfs: List[pd.DataFrame],
    iterations: int,
) -> Dict[Tuple[str, int], float]:
    """Benchmark each unique (module, test_idx) pair N times.
    
    Returns a dict mapping (module, test_idx) -> average execution time in ms.
    """
    # Collect all unique (module, test_idx) pairs across all orderings
    unique_tests = set()
    for order_df in order_dfs:
        for _, row in order_df.iterrows():
            module = str(row["module"])
            test_idx = int(row["test_idx"])
            unique_tests.add((module, test_idx))
    
    unique_tests = sorted(unique_tests)
    total = len(unique_tests)
    
    print(f"\nBenchmarking {total} unique tests x {iterations} iterations...")
    print(f"Estimated time: ~{total * iterations * 0.027 / 60:.1f} minutes\n")
    
    timing_results: Dict[Tuple[str, int], float] = {}
    
    for i, (module, test_idx) in enumerate(unique_tests):
        binary_name = MODULE_BINARIES.get(module)
        if binary_name is None:
            timing_results[(module, test_idx)] = 0.0
            continue
        
        binary_path = resolve_binary_path(binary_name)
        if binary_path is None:
            timing_results[(module, test_idx)] = 0.0
            continue
        
        # Run N iterations and measure total time
        cmd = [str(binary_path), str(test_idx)]
        elapsed_total = 0.0
        
        for _ in range(iterations):
            start = time.perf_counter()
            subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            elapsed_total += (time.perf_counter() - start) * 1000.0  # ms
        
        avg_ms = elapsed_total / iterations
        timing_results[(module, test_idx)] = avg_ms
        
        # Progress reporting every 10 tests
        if (i + 1) % 10 == 0 or (i + 1) == total:
            pct = 100.0 * (i + 1) / total
            print(f"  [{i+1}/{total}] ({pct:.0f}%) {module}:{test_idx} avg={avg_ms:.3f}ms")
    
    print(f"\nBenchmarking complete. {total} tests measured.\n")
    return timing_results


def save_test_timing(
    timing: Dict[Tuple[str, int], float],
    output_path: Path,
    iterations: int,
) -> None:
    """Save per-test timing results to CSV."""
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["module", "test_idx", "avg_time_ms", "iterations"])
        for (module, test_idx), avg_ms in sorted(timing.items()):
            writer.writerow([module, test_idx, f"{avg_ms:.4f}", iterations])
    print(f"Wrote per-test timing to {output_path}")


def run_fault_detection_single(order_df: pd.DataFrame) -> Dict[str, Tuple[int, int]]:
    """Run one pass of fault detection to identify WHICH test detects each fault.
    
    Returns dict: module -> (cumulative_idx, test_idx) for detected faults.
    """
    detected_modules: Dict[str, Tuple[int, int]] = {}
    cumulative_idx = 0
    
    for _, row in order_df.iterrows():
        module = str(row["module"])
        test_idx = int(row["test_idx"])
        
        if module in detected_modules:
            cumulative_idx += 1
            continue
        
        binary_name = MODULE_BINARIES.get(module)
        if binary_name is None:
            cumulative_idx += 1
            continue
        
        binary_path = resolve_binary_path(binary_name)
        if binary_path is None:
            cumulative_idx += 1
            continue
        
        # Run test once to check if it detects the fault
        completed = subprocess.run(
            [str(binary_path), str(test_idx)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=os.environ.copy(),
            check=False,
        )
        
        # Return code 1 = test failed = mutant detected
        if completed.returncode == 1:
            detected_modules[module] = (cumulative_idx, test_idx)
        
        cumulative_idx += 1
    
    return detected_modules


def compute_ttffd_from_timing(
    order_df: pd.DataFrame,
    strategy_name: str,
    timing: Dict[Tuple[str, int], float],
    detected_faults: Dict[str, Tuple[int, int]],
) -> List[FaultDetectionResult]:
    """Compute TTFFD for each module by summing per-test average times in order.
    
    Walk through the test ordering and accumulate avg execution time.
    When we reach the test that first detects a module's fault (identified by
    the detection pass), record the cumulative time as ttffd_time_ms.
    """
    results = []
    modules_in_order = get_modules_in_order(order_df)
    
    # Build a map: module -> cumulative_idx where fault was detected
    detection_points = {}
    for module, (cum_idx, test_idx) in detected_faults.items():
        detection_points[module] = cum_idx
    
    # Walk ordering and accumulate time
    cumulative_time_ms = 0.0
    cumulative_idx = 0
    recorded_modules = set()
    
    for _, row in order_df.iterrows():
        module = str(row["module"])
        test_idx = int(row["test_idx"])
        
        # Add this test's average execution time
        avg_time = timing.get((module, test_idx), 0.0)
        cumulative_time_ms += avg_time
        
        # Check if this is the detection point for this module
        if module in detection_points and module not in recorded_modules:
            if cumulative_idx == detection_points[module]:
                recorded_modules.add(module)
                results.append(FaultDetectionResult(
                    module=module,
                    strategy=strategy_name,
                    test_order_idx=cumulative_idx,
                    detected=True,
                    ttffd_time_ms=cumulative_time_ms,
                    detecting_test_idx=test_idx,
                ))
        
        cumulative_idx += 1
    
    # Add not-detected results
    total_time = cumulative_time_ms  # total time for full ordering
    for module in modules_in_order:
        if module not in recorded_modules:
            results.append(FaultDetectionResult(
                module=module,
                strategy=strategy_name,
                test_order_idx=-1,
                detected=False,
                ttffd_time_ms=total_time,
                detecting_test_idx=-1,
            ))
    
    return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run fault injection tests")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory containing order_*.csv and to write fault results",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=1000,
        help="Number of times to run each test for timing (default: 1000)",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point."""
    args = parse_args()
    output_dir = args.output_dir
    iterations = args.iterations
    
    order_baseline_path = output_dir / "order_baseline.csv"
    order_prioritized_path = output_dir / "order_prioritized.csv"
    fault_results_path = output_dir / "fault_results.csv"
    fault_summary_path = output_dir / "fault_summary.csv"
    test_timing_path = output_dir / "test_timing.csv"
    
    # Load test orders
    if not order_baseline_path.exists() or not order_prioritized_path.exists():
        print(f"Test orders not found in {output_dir}. Run list_tests.py first.")
        return
    
    baseline_order = read_test_order(order_baseline_path)
    prioritized_order = read_test_order(order_prioritized_path)
    
    modules = list(MODULE_BINARIES.keys())
    
    print(f"Testing {len(modules)} modules with hardcoded mutants...")
    print(f"Baseline test order: {len(baseline_order)} tests")
    print(f"Prioritized test order: {len(prioritized_order)} tests")
    print(f"Timing iterations: {iterations}")
    print()
    print("NOTE: Each module contains a hardcoded mutant. Tests detect faults by failing.")
    print()
    
    # =========================================================================
    # PHASE 1: Benchmark per-test execution times (N iterations each)
    # =========================================================================
    print("=" * 60)
    print(f"PHASE 1: Benchmarking per-test execution times ({iterations} iterations)")
    print("=" * 60)
    
    timing = benchmark_all_tests(
        [baseline_order, prioritized_order],
        iterations=iterations,
    )
    
    # Save timing data
    save_test_timing(timing, test_timing_path, iterations)
    
    # =========================================================================
    # PHASE 2: Detect faults (single pass) then compute TTFFD from timing
    # =========================================================================
    print("=" * 60)
    print("PHASE 2: Fault detection & TTFFD computation")
    print("=" * 60)
    
    # Run single detection pass for each strategy
    print("\nRunning BASELINE fault detection (single pass)...")
    baseline_detected = run_fault_detection_single(baseline_order)
    
    print("Running PRIORITIZED fault detection (single pass)...")
    prioritized_detected = run_fault_detection_single(prioritized_order)
    
    # Compute TTFFD from averaged timing data
    print("\nComputing TTFFD from benchmarked timing data...")
    baseline_results = compute_ttffd_from_timing(
        baseline_order, "baseline", timing, baseline_detected
    )
    prioritized_results = compute_ttffd_from_timing(
        prioritized_order, "prioritized", timing, prioritized_detected
    )
    
    all_results = baseline_results + prioritized_results
    
    # Write results
    with fault_results_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "module", "strategy", 
            "test_order_idx", "detected", "ttffd_time_ms", "detecting_test_idx"
        ])
        for result in all_results:
            writer.writerow([
                result.module,
                result.strategy,
                result.test_order_idx,
                int(result.detected),
                f"{result.ttffd_time_ms:.3f}",
                result.detecting_test_idx,
            ])
    
    print(f"\nWrote fault results to {fault_results_path}")
    
    # Compute summary statistics
    results_df = pd.DataFrame([
        {
            "module": r.module,
            "strategy": r.strategy,
            "test_order_idx": r.test_order_idx,
            "detected": r.detected,
            "ttffd_time_ms": r.ttffd_time_ms,
        }
        for r in all_results
    ])
    
    # Summary by strategy
    print("\n" + "="*60)
    print("FAULT DETECTION SUMMARY")
    print("="*60)
    
    for strategy in ["baseline", "prioritized"]:
        strategy_data = results_df[results_df["strategy"] == strategy]
        detected = strategy_data["detected"].sum()
        total = len(strategy_data)
        detected_data = strategy_data[strategy_data["detected"]]
        avg_idx = detected_data["test_order_idx"].mean() if len(detected_data) > 0 else 0
        avg_time = detected_data["ttffd_time_ms"].mean() if len(detected_data) > 0 else 0
        
        print(f"\n{strategy.upper()} Strategy:")
        print(f"  Faults detected: {detected}/{total}")
        print(f"  Detection rate: {100.0*detected/total:.1f}%")
        if detected > 0:
            print(f"  Average test index at detection: {avg_idx:.1f}")
            print(f"  Average TTFFD (wall-clock): {avg_time:.3f} ms")
    
    # Compare strategies
    baseline_detected_data = results_df[
        (results_df["strategy"] == "baseline") & (results_df["detected"])
    ]
    prioritized_detected_data = results_df[
        (results_df["strategy"] == "prioritized") & (results_df["detected"])
    ]
    
    baseline_avg_time = baseline_detected_data["ttffd_time_ms"].mean() if len(baseline_detected_data) > 0 else 0
    prioritized_avg_time = prioritized_detected_data["ttffd_time_ms"].mean() if len(prioritized_detected_data) > 0 else 0
    baseline_avg_idx = baseline_detected_data["test_order_idx"].mean() if len(baseline_detected_data) > 0 else 0
    prioritized_avg_idx = prioritized_detected_data["test_order_idx"].mean() if len(prioritized_detected_data) > 0 else 0
    
    if baseline_avg_time > 0 and prioritized_avg_time > 0:
        improvement_time = 100.0 * (baseline_avg_time - prioritized_avg_time) / baseline_avg_time
        improvement_idx = 100.0 * (baseline_avg_idx - prioritized_avg_idx) / baseline_avg_idx if baseline_avg_idx > 0 else 0
        print(f"\n{'='*60}")
        print(f"PRIORITIZATION IMPROVEMENT:")
        print(f"  Time-based (TTFFD):  {improvement_time:.1f}%")
        print(f"    Baseline avg:      {baseline_avg_time:.3f} ms")
        print(f"    Prioritized avg:   {prioritized_avg_time:.3f} ms")
        print(f"  Index-based:         {improvement_idx:.1f}%")
        print(f"    Baseline avg idx:  {baseline_avg_idx:.1f}")
        print(f"    Prioritized avg idx: {prioritized_avg_idx:.1f}")
        print(f"  Timing iterations:   {iterations}")
        print("="*60)
    
    # Save summary
    summary = results_df.groupby(["strategy"]).agg({
        "detected": ["sum", "count"],
        "test_order_idx": ["mean", "median", "std"],
        "ttffd_time_ms": ["mean", "median", "std"],
    }).round(2)
    
    summary.to_csv(fault_summary_path)
    print(f"\nWrote summary to {fault_summary_path}")
    print(f"\nOutput directory: {output_dir}")


if __name__ == "__main__":
    main()

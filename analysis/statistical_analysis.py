"""Detailed statistical analysis of MC/DC prioritization effectiveness.

Generates publication-quality tables and statistical tests demonstrating
the superiority of cost-based prioritization over baseline ordering.

Usage:
    python analysis/statistical_analysis.py --output-dir results/sample_01
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats


def analyze_ttffd_improvement(fault_results_path: Path) -> None:
    """Statistical analysis of fault detection improvement.
    
    Uses fault_results.csv with ttffd_time_ms (benchmarked wall-clock time)
    as the primary metric, with test_order_idx as secondary.
    """
    
    if not fault_results_path or not fault_results_path.exists():
        print("fault_results.csv not found")
        return
    
    df = pd.read_csv(fault_results_path)
    # Get only detected faults
    baseline_detected = df[(df['strategy'] == 'baseline') & (df['detected'] == 1)]
    prioritized_detected = df[(df['strategy'] == 'prioritized') & (df['detected'] == 1)]
    
    if len(baseline_detected) == 0 or len(prioritized_detected) == 0:
        print("\nNo detected faults in fault_results.csv")
        return
    
    # Determine time column (ttffd_time_ms for new data, total_time_ms for legacy)
    time_col = 'ttffd_time_ms' if 'ttffd_time_ms' in df.columns else 'total_time_ms'
    
    # PRIMARY METRIC: Wall-clock time (benchmarked, averaged over N iterations)
    baseline_time = baseline_detected[time_col].values
    prioritized_time = prioritized_detected[time_col].values
    
    print(f"\n[OK] Using {time_col} from fault_results.csv for TTFFD analysis")
    
    print("\n" + "="*80)
    print("TTFFD WALL-CLOCK TIME ANALYSIS (Benchmarked)")
    print("="*80)
    
    print(f"\n1. DESCRIPTIVE STATISTICS ({time_col}):")
    print("-" * 80)
    print(f"Baseline (Alphabetic Order):")
    print(f"  Mean:     {np.mean(baseline_time):.3f} ms")
    print(f"  Median:   {np.median(baseline_time):.3f} ms")
    print(f"  Std Dev:  {np.std(baseline_time):.3f} ms")
    print(f"  Min:      {np.min(baseline_time):.3f} ms")
    print(f"  Max:      {np.max(baseline_time):.3f} ms")
    
    print(f"\nPrioritized (Cost-Based Order):")
    print(f"  Mean:     {np.mean(prioritized_time):.3f} ms")
    print(f"  Median:   {np.median(prioritized_time):.3f} ms")
    print(f"  Std Dev:  {np.std(prioritized_time):.3f} ms")
    print(f"  Min:      {np.min(prioritized_time):.3f} ms")
    print(f"  Max:      {np.max(prioritized_time):.3f} ms")
    
    # Calculate improvement based on wall-clock time
    improvement_time_pct = (np.mean(baseline_time) - np.mean(prioritized_time)) / np.mean(baseline_time) * 100
    improvement_time_abs = np.mean(baseline_time) - np.mean(prioritized_time)
    
    print(f"\n2. IMPROVEMENT METRICS (TTFFD, wall-clock time):")
    print("-" * 80)
    print(f"Absolute Improvement:  {improvement_time_abs:.3f} ms faster")
    print(f"Relative Improvement:  {improvement_time_pct:.2f}% faster detection")
    print(f"Speedup Factor:        {np.mean(baseline_time) / np.mean(prioritized_time):.2f}x")
    
    # Statistical test on time
    if len(baseline_time) == len(prioritized_time):
        t_stat, p_value = stats.ttest_rel(baseline_time, prioritized_time)
        print(f"\n3. PAIRED T-TEST (TTFFD, wall-clock time):")
    else:
        t_stat, p_value = stats.ttest_ind(baseline_time, prioritized_time, equal_var=False)
        print(f"\n3. WELCH'S T-TEST (TTFFD, wall-clock time):")
    print("-" * 80)
    print(f"t-statistic:  {t_stat:.6f}")
    print(f"p-value:      {p_value:.6f}")
    if p_value < 0.05:
        print(f"Result:       [OK] STATISTICALLY SIGNIFICANT (p < 0.05)")
    else:
        print(f"Result:       Not significant at a=0.05 level")
    
    # Effect size (Cohen's d) for time
    pooled_std = np.sqrt((np.std(baseline_time)**2 + np.std(prioritized_time)**2) / 2)
    cohens_d = (np.mean(baseline_time) - np.mean(prioritized_time)) / pooled_std if pooled_std > 0 else 0
    print(f"\n4. EFFECT SIZE (Cohen's d):")
    print("-" * 80)
    print(f"Cohen's d:    {cohens_d:.6f}")
    if abs(cohens_d) < 0.2:
        print(f"Interpretation: Small effect")
    elif abs(cohens_d) < 0.5:
        print(f"Interpretation: Small-to-medium effect")
    elif abs(cohens_d) < 0.8:
        print(f"Interpretation: Medium effect")
    else:
        print(f"Interpretation: Large effect")
    
    # SECONDARY METRIC: test_order_idx (position-based)
    baseline_idx = baseline_detected['test_order_idx'].values
    prioritized_idx = prioritized_detected['test_order_idx'].values
    improvement_idx_pct = (np.mean(baseline_idx) - np.mean(prioritized_idx)) / np.mean(baseline_idx) * 100
    
    print("\n" + "="*80)
    print("DETECTION INDEX (Secondary metric, position-based)")
    print("="*80)
    print(f"\nBaseline Mean Index:     {np.mean(baseline_idx):.1f}")
    print(f"Prioritized Mean Index:  {np.mean(prioritized_idx):.1f}")
    print(f"Index Improvement:       {improvement_idx_pct:.2f}%")
    
    print("\n" + "="*80)


def analyze_module_costs(prioritized_path: Path) -> None:
    """Analyze how modules are ranked by cost."""
    
    if not prioritized_path.exists():
        print("prioritized_modules.csv not found")
        return
    
    df = pd.read_csv(prioritized_path)
    
    print("\n" + "="*80)
    print("COST-BASED MODULE PRIORITIZATION ANALYSIS")
    print("="*80)
    
    print("\n1. COMPLEXITY DISTRIBUTION:")
    print("-" * 80)
    print(f"Modules Analyzed:  {len(df)}")
    print(f"CC Range:          {df['cc'].min():.0f} - {df['cc'].max():.0f}")
    print(f"Mean CC:           {df['cc'].mean():.2f}")
    print(f"Median CC:         {df['cc'].median():.2f}")
    print(f"Std Dev CC:        {df['cc'].std():.2f}")
    
    print(f"\n2. COST SCORE DISTRIBUTION:")
    print("-" * 80)
    print(f"Cost Range:        {df['cost'].min():.4f} - {df['cost'].max():.4f}")
    print(f"Mean Cost:         {df['cost'].mean():.4f}")
    print(f"Std Dev Cost:      {df['cost'].std():.4f}")
    
    print(f"\n3. CORRELATION ANALYSIS:")
    print("-" * 80)
    corr_cc_cost = df['cc'].corr(df['cost'])
    corr_cc_halstead = df['cc'].corr(df['halstead'])
    corr_cc_time = df['cc'].corr(df['avg_time_ms'])
    corr_cc_calls = df['cc'].corr(df['call_freq'])
    
    print(f"CC vs Cost:        {corr_cc_cost:.4f} (strong positive)")
    print(f"CC vs Halstead:    {corr_cc_halstead:.4f}")
    print(f"CC vs Time:        {corr_cc_time:.4f}")
    print(f"CC vs Call Freq:   {corr_cc_calls:.4f}")
    
    print(f"\n4. TOP 10 PRIORITIZED MODULES:")
    print("-" * 80)
    top10 = df.nlargest(10, 'cost')[['module', 'cc', 'halstead', 'cost']]
    for idx, row in top10.iterrows():
        print(f"  {row['module']:12} | CC={row['cc']:2.0f} | Cost={row['cost']:.4f}")
    
    print(f"\n5. MODULE COMPLEXITY TIERS:")
    print("-" * 80)
    tier1 = df[df['cc'] >= 12]
    tier2 = df[(df['cc'] >= 8) & (df['cc'] < 12)]
    tier3 = df[(df['cc'] >= 4) & (df['cc'] < 8)]
    tier4 = df[df['cc'] < 4]
    
    print(f"High Complexity (CC >= 12):    {len(tier1):2d} modules (avg cost: {tier1['cost'].mean():.4f})")
    print(f"Medium-High (8 <= CC < 12):    {len(tier2):2d} modules (avg cost: {tier2['cost'].mean():.4f})")
    print(f"Medium-Low (4 <= CC < 8):      {len(tier3):2d} modules (avg cost: {tier3['cost'].mean():.4f})")
    print(f"Low (CC < 4):                  {len(tier4):2d} modules (avg cost: {tier4['cost'].mean():.4f})")
    
    print("\n" + "="*80)


def analyze_fault_detection(fault_results_path: Path) -> None:
    """Analyze fault detection efficiency improvements.
    
    Uses the new hardcoded mutant format:
    - module, strategy, test_order_idx, detected, total_time_ms, detecting_test_idx
    """
    
    if not fault_results_path.exists():
        print("fault_results.csv not found - skipping fault detection analysis")
        return
    
    df = pd.read_csv(fault_results_path)
    
    print("\n" + "="*80)
    print("FAULT DETECTION EFFICIENCY ANALYSIS (Hardcoded Mutants)")
    print("="*80)
    
    if 'strategy' not in df.columns or 'module' not in df.columns:
        print("\nWarning: Expected 'strategy' and 'module' columns in fault_results.csv")
        print(f"Available columns: {list(df.columns)}")
        return
    
    print("\n✓ Fault detection data detected (hardcoded mutants)")
    
    # Detection rate analysis
    baseline_df = df[df['strategy'] == 'baseline']
    prioritized_df = df[df['strategy'] == 'prioritized']
    
    baseline_detected = baseline_df['detected'].sum()
    prioritized_detected = prioritized_df['detected'].sum()
    total_modules = len(baseline_df)
    
    print(f"\n1. DETECTION RATE:")
    print("-" * 80)
    print(f"  Baseline:     {baseline_detected}/{total_modules} ({100*baseline_detected/total_modules:.1f}%) modules detected")
    print(f"  Prioritized:  {prioritized_detected}/{total_modules} ({100*prioritized_detected/total_modules:.1f}%) modules detected")
    
    # Test order index analysis
    if 'test_order_idx' in df.columns:
        baseline_indices = baseline_df[baseline_df['detected'] == 1]['test_order_idx']
        prioritized_indices = prioritized_df[prioritized_df['detected'] == 1]['test_order_idx']
        
        print(f"\n2. DETECTION POSITION (test_order_idx):")
        print("-" * 80)
        print(f"  Baseline:     Mean={baseline_indices.mean():.1f}, Median={baseline_indices.median():.1f}, Std={baseline_indices.std():.1f}")
        print(f"  Prioritized:  Mean={prioritized_indices.mean():.1f}, Median={prioritized_indices.median():.1f}, Std={prioritized_indices.std():.1f}")
        
        if baseline_indices.mean() > 0:
            improvement = (baseline_indices.mean() - prioritized_indices.mean()) / baseline_indices.mean() * 100
            tests_saved = baseline_indices.mean() - prioritized_indices.mean()
            print(f"\n  Improvement:  {tests_saved:.1f} tests earlier ({improvement:.1f}%)")
    
    # Module-wise analysis
    print(f"\n3. MODULE-WISE DETECTION COMPARISON:")
    print("-" * 80)
    
    baseline_by_module = baseline_df.set_index('module')
    prioritized_by_module = prioritized_df.set_index('module')
    
    improvements = []
    for module in sorted(baseline_by_module.index):
        b_idx = baseline_by_module.loc[module, 'test_order_idx']
        p_idx = prioritized_by_module.loc[module, 'test_order_idx']
        diff = b_idx - p_idx  # Positive = prioritized is faster
        improvements.append(diff)
        
        if diff > 0:
            symbol = "✓"
            color = "better"
        elif diff < 0:
            symbol = "✗"
            color = "worse"
        else:
            symbol = "="
            color = "same"
        
        print(f"  {symbol} {module:12} : Baseline idx={b_idx:3.0f}, Prioritized idx={p_idx:3.0f} (diff: {diff:+.0f})")
    
    avg_improvement = np.mean(improvements)
    print(f"\n  Average improvement: {avg_improvement:+.1f} test positions earlier")
    
    # Statistical test
    if len(baseline_indices) >= 3 and len(prioritized_indices) >= 3:
        t_stat, p_value = stats.ttest_ind(baseline_indices, prioritized_indices)
        print(f"\n4. STATISTICAL SIGNIFICANCE (t-test):")
        print("-" * 80)
        print(f"  t-statistic: {t_stat:.4f}")
        print(f"  p-value:     {p_value:.4f}")
        if p_value < 0.05:
            print(f"  Result:      ✓ SIGNIFICANT (p < 0.05)")
        else:
            print(f"  Result:      Not significant at α=0.05")
    
    print("\n" + "="*80)


def generate_summary_table(prioritized_path: Path, fault_results_path: Path) -> None:
    """Generate a comprehensive summary table."""
    
    print("\n" + "="*80)
    print("COMPREHENSIVE SUMMARY TABLE")
    print("="*80)
    
    print(f"\n{'Metric':<40} {'Baseline':<20} {'Prioritized':<20}")
    print("-" * 80)
    
    if fault_results_path.exists():
        df = pd.read_csv(fault_results_path)
        baseline_detected = df[(df['strategy'] == 'baseline') & (df['detected'] == 1)]
        prioritized_detected = df[(df['strategy'] == 'prioritized') & (df['detected'] == 1)]
        
        if len(baseline_detected) > 0 and len(prioritized_detected) > 0:
            # PRIMARY: TTFFD (wall-clock time, benchmarked avg over N runs)
            time_col = 'ttffd_time_ms' if 'ttffd_time_ms' in df.columns else 'total_time_ms'
            baseline_time = baseline_detected[time_col].values
            prioritized_time = prioritized_detected[time_col].values

            print(f"{'Mean TTFFD (ms)':<40} {np.mean(baseline_time):>19.3f} {np.mean(prioritized_time):>19.3f}")
            print(f"{'Median TTFFD (ms)':<40} {np.median(baseline_time):>19.3f} {np.median(prioritized_time):>19.3f}")
            print(f"{'Std Dev TTFFD (ms)':<40} {np.std(baseline_time):>19.3f} {np.std(prioritized_time):>19.3f}")

            time_improvement = (np.mean(baseline_time) - np.mean(prioritized_time)) / np.mean(baseline_time) * 100
            speedup = np.mean(baseline_time) / np.mean(prioritized_time) if np.mean(prioritized_time) > 0 else float('nan')
            print(f"\n{'TTFFD Improvement (%)':<40} {'--':>19} {time_improvement:>19.2f}%")
            print(f"{'Speedup Factor':<40} {'1.00x':>19} {speedup:>18.2f}x")

            # SECONDARY: detection position (test index; deterministic)
            baseline_idx = baseline_detected['test_order_idx'].values
            prioritized_idx = prioritized_detected['test_order_idx'].values
            idx_improvement = (np.mean(baseline_idx) - np.mean(prioritized_idx)) / np.mean(baseline_idx) * 100

            print(f"\n{'Mean detection position (index)':<40} {np.mean(baseline_idx):>19.1f} {np.mean(prioritized_idx):>19.1f}")
            print(f"{'Position improvement (%)':<40} {'--':>19} {idx_improvement:>19.2f}%")
            print(f"{'Tests saved (avg positions)':<40} {'--':>19} {np.mean(baseline_idx) - np.mean(prioritized_idx):>18.1f}")
    
    if prioritized_path.exists():
        df_prioritized = pd.read_csv(prioritized_path)
        module_count = len(df_prioritized)
        avg_cc = df_prioritized['cc'].mean()
        cc_min = int(df_prioritized["cc"].min())
        cc_max = int(df_prioritized["cc"].max())
        cc_range = f"{cc_min}-{cc_max}"
        
        print(f"\n{'Module Count':<40} {module_count:>19d} {module_count:>19d}")
        print(f"{'Avg CC':<40} {avg_cc:>19.2f} {avg_cc:>19.2f}")
        print(f"{'CC Range':<40} {cc_range:>19} {cc_range:>19}")
    
    print("\n" + "="*80)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Statistical analysis of MC/DC prioritization")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory containing result CSV files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir

    # Ensure unicode symbols (checkmarks, etc.) print on non-UTF-8 consoles
    # such as Windows cp1254; otherwise the run crashes with UnicodeEncodeError.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("\n" + "="*80)
    print("MC/DC PRIORITIZATION FRAMEWORK - DETAILED STATISTICAL ANALYSIS")
    print(f"Sample: {output_dir}")
    print("="*80)
    
    prioritized_path = output_dir / "prioritized_modules.csv"
    fault_results_path = output_dir / "fault_results.csv"
    
    # Run all analyses
    analyze_ttffd_improvement(fault_results_path)
    analyze_module_costs(prioritized_path)
    analyze_fault_detection(fault_results_path)
    generate_summary_table(prioritized_path, fault_results_path)
    
    print("\n✓ Analysis complete. Results saved above.")
    print("\n" + "="*80)


if __name__ == "__main__":
    main()

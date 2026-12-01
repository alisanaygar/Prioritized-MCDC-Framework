"""
EXECUTION PLAYBOOK: Prioritized MC/DC Verification Framework

This script orchestrates the complete workflow:
1. Cost classification and test prioritization
2. Fault catalog review
3. Fault injection simulation
4. Strategy comparison and analysis
5. Report generation

Usage:
    python scripts/playbook.py --sample sample_01_baseline_weights
    python scripts/playbook.py --sample sample_02_cc_only --all
"""

from __future__ import annotations

import argparse
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional


RESULTS_DIR = Path("results")

# Scripts in execution order (with output-dir support)
PLAYBOOK_STATIC = [
    ("scripts/measure_static_metrics_lizard.py", "Measure static metrics using Lizard", False),
    ("scripts/measure_dynamic_metrics.py", "Measure dynamic metrics (wall-clock time + call-graph degree)", False),
]

PLAYBOOK_SAMPLE = [
    ("scripts/compute_cost.py", "Compute cost scores for modules", True),
    ("scripts/list_tests.py", "Generate baseline and prioritized test orders", True),
    ("scripts/generate_fault_injection.py", "Report fault injection status (hardcoded mutants)", False),
    ("scripts/run_fault_injection.py", "Run fault detection with hardcoded mutants (1000 iterations)", "custom"),
]

OUTPUT_FILES = [
    "prioritized_modules.csv",
    "order_baseline.csv",
    "order_prioritized.csv",
    "fault_results.csv",
    "fault_summary.csv",
]


def run_script(script_path: str, description: str, output_dir: Path = None) -> bool:
    """Run a Python script and report results."""
    print(f"\n{'='*70}")
    print(f"STEP: {description}")
    print(f"{'='*70}")
    
    cmd = [sys.executable, script_path]
    if output_dir:
        cmd.extend(["--output-dir", str(output_dir)])
    
    print(f"Running: {' '.join(cmd)}\n")
    
    try:
        result = subprocess.run(
            cmd,
            check=True,
            text=True,
            capture_output=False,
        )
        print(f"[OK] Completed: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] Failed: {description}")
        print(f"  Error code: {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"[FAIL] Script not found: {script_path}")
        return False


def run_script_with_args(script_path: str, description: str, args: List[str]) -> bool:
    """Run a Python script with explicit extra arguments."""
    print(f"\n{'='*70}")
    print(f"STEP: {description}")
    print(f"{'='*70}")

    cmd = [sys.executable, script_path] + args
    print(f"Running: {' '.join(cmd)}\n")

    try:
        subprocess.run(cmd, check=True, text=True, capture_output=False)
        print(f"[OK] Completed: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] Failed: {description}")
        print(f"  Error code: {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"[FAIL] Script not found: {script_path}")
        return False


def verify_outputs(output_dir: Path) -> bool:
    """Verify that all expected output files were generated."""
    print(f"\n{'='*70}")
    print(f"VERIFICATION: {output_dir}")
    print(f"{'='*70}")
    
    all_present = True
    for output_file in OUTPUT_FILES:
        path = output_dir / output_file
        exists = path.exists()
        status = "[OK]" if exists else "[FAIL]"
        print(f"{status} {output_file}")
        if not exists:
            all_present = False
    
    return all_present


def print_summary(output_dir: Path) -> None:
    """Print execution summary and next steps."""
    print(f"\n{'='*70}")
    print(f"EXECUTION COMPLETE - Sample: {output_dir.name}")
    print(f"{'='*70}")
    print()
    print(f"OUTPUT DIRECTORY: {output_dir}")
    print()
    print("OUTPUT FILES GENERATED:")
    print()
    print("1. Modules & Prioritization:")
    print(f"   - {output_dir}/prioritized_modules.csv: Cost scores for each module")
    print()
    print("2. Test Orders:")
    print(f"   - {output_dir}/order_baseline.csv: Alphabetic order")
    print(f"   - {output_dir}/order_prioritized.csv: By cost score (proposed)")
    print()
    print("3. Fault Detection Results (Hardcoded Mutants):")
    print(f"   - {output_dir}/fault_results.csv: Per-module fault detection results")
    print(f"   - {output_dir}/fault_summary.csv: Summary statistics by strategy")
    print()
    print("NEXT STEPS:")
    print()
    print("1. Review the prioritization:")
    print(f"   cat/type {output_dir}/prioritized_modules.csv")
    print()
    print("2. Check fault detection results:")
    print(f"   cat/type {output_dir}/fault_results.csv")
    print()
    print("3. Run statistical analysis:")
    print(f"   python analysis/statistical_analysis.py --output-dir {output_dir}")
    print()
    print("4. Check generated comparative figures:")
    print(f"   - {output_dir}/fig_apfd_comparison.pdf")
    print(f"   - {output_dir}/fig_all_configurations_comparison.pdf")
    print()

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run prioritized MC/DC verification workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python scripts/playbook.py --sample sample_01_baseline_weights
    python scripts/playbook.py --sample sample_02_cc_only
    python scripts/playbook.py --list-samples
        """
    )
    parser.add_argument(
        "--sample",
        type=str,
        required=False,
        help="Sample name (will create results/<sample>/ directory)",
    )
    parser.add_argument(
        "--skip-static",
        action="store_true",
        help="Skip static/dynamic metric measurement (use existing data)",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=1000,
        help="Timing iterations per test for fault injection (default: 1000)",
    )
    parser.add_argument(
        "--list-samples",
        action="store_true",
        help="List existing samples in results/ directory",
    )
    return parser.parse_args()


def list_samples() -> None:
    """List existing samples."""
    print("\nExisting samples in results/:")
    print("-" * 40)
    if RESULTS_DIR.exists():
        samples = sorted([d.name for d in RESULTS_DIR.iterdir() if d.is_dir()])
        if samples:
            for s in samples:
                print(f"  - {s}")
        else:
            print("  (no samples found)")
    else:
        print("  (results/ directory not found)")
    print()


def main() -> int:
    """Main execution."""
    args = parse_args()
    
    if args.list_samples:
        list_samples()
        return 0
    
    if not args.sample:
        print("Error: --sample is required. Use --list-samples to see existing samples.")
        return 1
    
    output_dir = RESULTS_DIR / args.sample
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Ensure config.yaml is in the output dir for analysis scripts
    config_dest = output_dir / "config.yaml"
    if not config_dest.exists():
        default_config = Path("config/config.yaml")
        if default_config.exists():
            shutil.copy2(default_config, config_dest)
    
    print("PRIORITIZED MC/DC VERIFICATION FRAMEWORK")
    print("Automated Execution Playbook")
    print(f"\nSample: {args.sample}")
    print(f"Output: {output_dir}")
    print()
    
    failed_steps = []
    
    # Run static metric scripts (no output-dir needed)
    if not args.skip_static:
        for script_path, description, _ in PLAYBOOK_STATIC:
            if not run_script(script_path, description):
                failed_steps.append(description)
    else:
        print("\n[Skipping static/dynamic metric measurement]")
    
    # Run sample-specific scripts (with output-dir)
    for script_path, description, uses_output_dir in PLAYBOOK_SAMPLE:
        if uses_output_dir == "custom":
            # run_fault_injection.py with --iterations
            if not run_script_with_args(
                script_path,
                description,
                ["--output-dir", str(output_dir), "--iterations", str(args.iterations)],
            ):
                failed_steps.append(description)
        elif uses_output_dir:
            if script_path == "scripts/compute_cost.py":
                config_path = output_dir / "config.yaml"
                if not config_path.exists():
                    config_path = Path("config/config.yaml")
                if not run_script_with_args(
                    script_path,
                    description,
                    ["--output-dir", str(output_dir), "--config", str(config_path)],
                ):
                    failed_steps.append(description)
            else:
                if not run_script(script_path, description, output_dir):
                    failed_steps.append(description)
        else:
            if not run_script(script_path, description):
                failed_steps.append(description)
    
    # Verify outputs
    print()
    all_outputs_present = verify_outputs(output_dir)
    
    # Automatically generate plots
    print("\n" + "="*60)
    print("Generating cross-sample comparative figures...")
    print("="*60)
    if not run_script_with_args("analysis/plots.py", "Generate dynamic comparison figures", ["--output-dir", str(output_dir)]):
        failed_steps.append("Generate dynamic comparison figures")
    
    # Summary
    print_summary(output_dir)
    
    if failed_steps:
        print("FAILURES:")
        for step in failed_steps:
            print(f"  [FAIL] {step}")
        return 1
    elif not all_outputs_present:
        print("WARNING: Not all expected outputs were generated")
        return 1
    else:
        print("[OK] All steps completed successfully")
        return 0


if __name__ == "__main__":
    sys.exit(main())

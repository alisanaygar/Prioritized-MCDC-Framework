"""Generate baseline and prioritized test orders.

This script reads:
- prioritized_modules.csv (from output-dir)

and writes:
- order_baseline.csv  (numeric module order: logic1, logic2, ..., logic20)
- order_prioritized.csv (sorted by descending cost)

Usage:
    python scripts/list_tests.py --output-dir results/sample_01
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple
import re

import pandas as pd


ROOT = Path(".")
SRC_DIR = ROOT / "src"
TESTS_DIR = ROOT / "tests"


def _extract_module_number(module_name: str) -> str:
    """Just use the module name for sorting since we have meaningful names now."""
    return module_name


def get_test_counts() -> Dict[str, int]:
    """Dynamically get test counts for each logic module from test files."""
    test_counts = {}
    if TESTS_DIR.exists():
        for test_file in sorted(TESTS_DIR.glob("test_*.c")):
            # Extract module name: test_eps_power_mode.c -> eps_power_mode.c
            module_name = test_file.stem.replace("test_", "", 1) + ".c"
            
            # Count TEST_CASES entries by counting lines with "{ " pattern in the array
            content = test_file.read_text()
            # Find the TEST_CASES array and count entries
            # Match lines that look like test case entries: { value, value, ... }
            matches = re.findall(r'^\s*\{\s*[-\d]', content, re.MULTILINE)
            count = len(matches)
            
            if count > 0:
                test_counts[module_name] = count
            else:
                # Fallback to 4 if parsing fails
                test_counts[module_name] = 4
                
    return test_counts


TEST_COUNTS: Dict[str, int] = get_test_counts()


def _expand_order(module_sequence: List[str]) -> pd.DataFrame:
    """Create a (module, test_idx) dataframe for a given module order."""
    rows: List[Tuple[str, int]] = []

    for module in module_sequence:
        count = TEST_COUNTS.get(module, 0)
        for test_idx in range(count):
            rows.append((module, test_idx))

    return pd.DataFrame(rows, columns=["module", "test_idx"])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate baseline and prioritized test orders")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory containing prioritized_modules.csv and to write output files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir
    
    prioritized_path = output_dir / "prioritized_modules.csv"
    order_baseline_path = output_dir / "order_baseline.csv"
    order_prioritized_path = output_dir / "order_prioritized.csv"
    
    if not prioritized_path.exists():
        print(f"Error: {prioritized_path} not found. Run compute_cost.py first.")
        return
    
    prioritized_df = pd.read_csv(prioritized_path)

    # Baseline: modules in numeric order (logic1, logic2, ..., logic20)
    baseline_modules = sorted(TEST_COUNTS.keys(), key=_extract_module_number)
    baseline_df = _expand_order(baseline_modules)
    baseline_df.to_csv(order_baseline_path, index=False)

    # Prioritized: modules sorted by cost (already sorted in CSV)
    prioritized_modules = prioritized_df["module"].tolist()
    prioritized_order_df = _expand_order(prioritized_modules)
    prioritized_order_df.to_csv(order_prioritized_path, index=False)

    print(f"Output directory: {output_dir}")
    print("Wrote:")
    print(f"  {order_baseline_path}")
    print(f"  {order_prioritized_path}")


if __name__ == "__main__":
    main()

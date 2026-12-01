"""Compute cost scores for each module based on static and dynamic metrics.

This script reads:
- data/schemas/static_metrics.csv
- data/schemas/dynamic_metrics.csv
- config/config.yaml

It normalizes each metric to [0, 1] across modules and computes a weighted
structural-plus-dynamic cost value for each module, then writes the result to
prioritized_modules.csv.

Usage:
    python scripts/compute_cost.py --output-dir results/sample_01
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import pandas as pd
import yaml


DATA_DIR = Path("data/schemas")
CONFIG_PATH = Path("config/config.yaml")


@dataclass
class Weights:
    """Weights used in the cost function."""

    structural_weight: float
    dynamic_weight: float
    w_cc: float
    w_nloc: float
    w_params: float
    w_halstead: float
    w_time: float
    w_calls: float

    @classmethod
    def from_config(cls, config_path: Path) -> "Weights":
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        weights_cfg = data.get("weights", {})
        return cls(
            structural_weight=float(weights_cfg.get("structural_weight", 0.65)),
            dynamic_weight=float(weights_cfg.get("dynamic_weight", 0.35)),
            w_cc=float(weights_cfg.get("w_cc", 0.0)),
            w_nloc=float(weights_cfg.get("w_nloc", 0.0)),
            w_params=float(weights_cfg.get("w_params", 0.0)),
            w_halstead=float(weights_cfg.get("w_halstead", 0.0)),
            w_time=float(weights_cfg.get("w_time", 0.0)),
            w_calls=float(weights_cfg.get("w_calls", 0.0)),
        )


def _min_max_normalize(series: pd.Series) -> pd.Series:
    """Normalize a numeric series to [0, 1].

    If all values are identical, returns 0.0 for all entries.
    """
    min_val = float(series.min())
    max_val = float(series.max())
    if max_val <= min_val:
        return pd.Series(0.0, index=series.index)
    return (series - min_val) / (max_val - min_val)


def compute_costs(
    static_metrics_path: Path,
    dynamic_metrics_path: Path,
    weights: Weights,
) -> pd.DataFrame:
    """Compute per-module cost based on static and dynamic metrics."""
    static_df = pd.read_csv(static_metrics_path)
    dynamic_df = pd.read_csv(dynamic_metrics_path)

    merged = pd.merge(static_df, dynamic_df, on="module", how="inner")

    # Normalize metrics
    merged["cc_norm"] = _min_max_normalize(merged["cc"])
    merged["nloc_norm"] = _min_max_normalize(merged["nloc"])
    merged["params_norm"] = _min_max_normalize(merged["params"])
    merged["halstead_norm"] = _min_max_normalize(merged["halstead"])
    merged["avg_time_ms_norm"] = _min_max_normalize(merged["avg_time_ms"])
    merged["call_freq_norm"] = _min_max_normalize(merged["call_freq"])

    merged["structural_score"] = (
        weights.w_cc * merged["cc_norm"]
        + weights.w_nloc * merged["nloc_norm"]
        + weights.w_params * merged["params_norm"]
        + weights.w_halstead * merged["halstead_norm"]
    )

    merged["dynamic_score"] = (
        weights.w_time * merged["avg_time_ms_norm"]
        + weights.w_calls * merged["call_freq_norm"]
    )

    merged["cost"] = (
        weights.structural_weight * merged["structural_score"]
        + weights.dynamic_weight * merged["dynamic_score"]
    )

    result = merged.sort_values("cost", ascending=False).reset_index(drop=True)
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute cost scores for modules")
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help="Path to weight configuration YAML (default: config/config.yaml)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory to write output files (default: current directory)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    static_path = DATA_DIR / "static_metrics.csv"
    dynamic_path = DATA_DIR / "dynamic_metrics.csv"

    weights = Weights.from_config(args.config)
    result = compute_costs(static_path, dynamic_path, weights)

    output_path = output_dir / "prioritized_modules.csv"
    result.to_csv(output_path, index=False)

    print(f"Output directory: {output_dir}")
    print(f"Config: {args.config}")
    print(
        "Weights: "
        f"structural={weights.structural_weight}, dynamic={weights.dynamic_weight}, "
        f"CC={weights.w_cc}, NLOC={weights.w_nloc}, Params={weights.w_params}, "
        f"Halstead={weights.w_halstead}, Time={weights.w_time}, Calls={weights.w_calls}"
    )
    print(f"\nComputed cost for modules:\n")
    print(result[["module", "structural_score", "dynamic_score", "cost"]].to_string(index=False))
    print(f"\nWrote: {output_path}")


if __name__ == "__main__":
    main()

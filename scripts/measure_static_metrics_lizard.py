"""Measure static metrics using Lizard and populate static_metrics.csv.

This script runs Lizard in --csv mode on each cFS satellite module and computes:

    - cc       : cyclomatic complexity (sum of all functions per file)
    - nloc     : non-comment logical lines of code (sum)
    - params   : function parameter count (sum)
    - halstead : token count as Halstead proxy (sum)

Output: data/schemas/static_metrics.csv

Columns:
    module,cc,nloc,params,halstead

Usage:
    pip install lizard
    python3 scripts/measure_static_metrics_lizard.py
"""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path
from typing import Dict, Any, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data" / "schemas"
OUTPUT_PATH = DATA_DIR / "static_metrics.csv"

# cFS module names (source files)
CFS_MODULES = [
    "eps_power_mode.c", "eps_solar_panel.c",
    "adcs_mode_select.c", "adcs_detumble.c", "adcs_safe_mode.c",
    "cdh_cmd_dispatch.c", "cdh_watchdog.c", "cdh_memory_scrub.c",
    "comm_link_budget.c", "comm_packet_router.c",
    "thermal_heater.c", "thermal_radiator.c",
    "obc_task_sched.c", "obc_health_mon.c", "obc_error_handler.c",
    "nav_orbit_prop.c", "nav_eclipse_pred.c",
    "payload_data_mgmt.c", "payload_imaging.c",
    "fdir_fault_isolate.c",
    # Extended flight-software modules
    "eps_battery_charge.c", "adcs_wheel_desat.c", "cdh_time_sync.c",
    "comm_ground_contact.c", "thermal_louver.c", "obc_boot_mgr.c",
    "nav_gps_proc.c", "payload_compression.c", "prop_thruster_ctrl.c",
    "fdir_redundancy.c",
]

# Lizard command arguments: CSV output
LIZARD_ARGS: List[str] = ["lizard", "--csv", str(SRC_DIR)]


def _run_lizard() -> List[str]:
    """Run Lizard and return raw CSV lines."""
    proc = subprocess.run(
        LIZARD_ARGS,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    if proc.returncode != 0:
        raise RuntimeError(
            "Lizard failed. Check that it is installed and in PATH.\n"
            f"STDERR:\n{proc.stderr}"
        )

    lines = proc.stdout.splitlines()
    if not lines:
        raise RuntimeError("Lizard returned empty output.")

    return lines


def _aggregate_from_csv_lines(lines: List[str]) -> Dict[str, Dict[str, float]]:
    """
    Parse Lizard CSV output and aggregate per-module metrics.

    Typical Lizard CSV header:
        NLOC,CCN,token,PARAM,length,location
    Example line:
        12,4,123,2,20,src/eps_power_mode.c:eps_select_power_mode:42
    """
    metrics_by_module: Dict[str, Dict[str, float]] = {}

    reader = csv.reader(lines)
    for row in reader:
        if not row:
            continue

        # Skip header rows
        if row[0].strip().upper() == "NLOC":
            continue

        if len(row) < 6:
            continue

        # Parse numeric fields
        try:
            nloc = int(row[0])
            ccn = int(row[1])
            tokens = int(row[2])
        except ValueError:
            # Summary row or non-data line
            continue

        if len(row) > 6 and row[6].strip():
            module_name = Path(row[6].strip()).name
        else:
            location = row[5].strip()
            if not location:
                continue
            file_part = location.split(":", 1)[0]
            module_name = Path(file_part).name

        # Only include cFS modules
        if module_name not in CFS_MODULES:
            continue

        if module_name not in metrics_by_module:
            metrics_by_module[module_name] = {
                "cc": 0.0,
                "nloc": 0.0,
                "params": 0.0,
                "halstead": 0.0,
            }

        metrics_by_module[module_name]["cc"] += float(ccn)
        metrics_by_module[module_name]["nloc"] += float(nloc)
        metrics_by_module[module_name]["params"] += float(row[3])
        metrics_by_module[module_name]["halstead"] += float(tokens)

    if not metrics_by_module:
        raise RuntimeError(
            "Lizard CSV output parsed but no cFS module entries were found.\n"
            "Check that src/*.c files exist and Lizard is run on the correct directory."
        )

    return metrics_by_module


def main() -> None:
    lines = _run_lizard()
    metrics_by_module = _aggregate_from_csv_lines(lines)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["module", "cc", "nloc", "params", "halstead"])
        for module in sorted(metrics_by_module.keys()):
            cc = metrics_by_module[module]["cc"]
            nloc = metrics_by_module[module]["nloc"]
            params = metrics_by_module[module]["params"]
            halstead = metrics_by_module[module]["halstead"]
            writer.writerow([module, f"{cc:.0f}", f"{nloc:.0f}", f"{params:.0f}", f"{halstead:.0f}"])

    print("Static metrics (Lizard-based, CSV) written to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()

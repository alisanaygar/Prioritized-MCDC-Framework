# Prioritized MC/DC Framework

Cost-based prioritization of MC/DC test execution for early fault detection in safety-critical C software.

Each module gets a cost score from static metrics (cyclomatic complexity, NLOC, parameter count, Halstead proxy, measured with Lizard) and dynamic metrics (per-test wall-clock time, call frequency). The score is used to reorder the MC/DC test suite, and seeded mutants (`MUT_<MODULE>` macros) measure how early faults are detected.

Metrics:
- **TTFFD**: time to first fault detection, wall-clock ms from benchmarked per-test times.
- **APFD**: average percentage of faults detected, position based.
- **WPT**: wasted project time (studies 2 and 3). Project time lost before verification exposes the faults, priced with escape-cost multipliers:

  ```
  latency = 0.5 * (TTFFD + (1 - APFD/100) * T_suite)      scaled to the real campaign length
  WPT     = 1 * T_analysis + 3 * T_compile + 10 * latency
  ```

  `T_analysis` (metric measurement and cost sorting) is charged only to the cost-aware orderings; the random baseline needs no metrics. WPT is reported in cost-equivalent hours, not elapsed time, so it can exceed the campaign length. The campaign is 72 h of hardware-in-the-loop testing for study 2 and 34.4 h of test driving for study 3.
- **WPC**: wasted project cost (study 3). WPT converted to USD:

  ```
  WPC = R_eng * (T_analysis + 3 * T_compile) + 10 * sum_i(tau_i) * R_drive
  ```

  `tau_i` is the campaign time fault `i` stays undetected, `R_eng` = 120 USD/h (engineering) and `R_drive` = 2000 USD/h (proving ground). The rates are common factors, so they set the absolute numbers but do not change the percentage comparison between orderings.

The repository contains three studies that can be run independently.

| # | Study | Subject | Entry point | Output |
|---|-------|---------|-------------|--------|
| 1 | Single-configuration pipeline | 30 cFS-style space modules | `scripts/playbook.py` | `results/<sample>/` |
| 2 | Space sweep (10 weightings x 5 fault tiers) | 30 cFS-style space modules | `scripts/run_experiment_sweep.py` | `results/space_congress/` |
| 3 | Automotive sweep (ISO 26262) | 30 ASIL-rated automotive modules | `scripts/run_automotive_sweep.py` | `results/automotive/` |

## Requirements

- Python 3.10+
- CMake 3.15+ and a C compiler (MSVC or GCC)
- GCC with gcov (study 3 only: mutant characterization and call-frequency measurement)

```bash
pip install -r requirements.txt
```

## Repository layout

```
src/ include/ tests/     30 cFS-style modules, headers and MC/DC test drivers (studies 1-2)
CMakeLists.txt           build for studies 1-2 (-DMUTANTS="MUT_...;..." activates mutants)
config/config.yaml       cost-model weights for study 1
data/schemas/            measured static/dynamic metrics for the space modules
fault_catalog.csv        description of the seeded mutants
automotive/              30 automotive modules, tests, CMake, data and generator tools (study 3)
scripts/                 pipeline and sweep scripts
analysis/                statistics, plots and shared figure styling
results/                 precomputed summaries and figures of the three studies
```

## Study 1: Single-configuration pipeline

Measures metrics, computes module costs with the weights in `config/config.yaml`, builds baseline and prioritized test orders, runs fault injection and reports TTFFD/APFD.

```bash
cmake -S . -B build
cmake --build build --config Debug
python scripts/playbook.py --sample sample_cfs30
python analysis/statistical_analysis.py --output-dir results/sample_cfs30
```

- `--skip-static` reuses the metrics in `data/schemas/`.
- `--iterations N` sets timing iterations per test (default 1000, about one hour; use 10 for a quick check).
- On Windows, `.\run_sample.ps1 sample_cfs30` runs the pipeline and the analysis in one go.

Outputs in `results/<sample>/`: `prioritized_modules.csv`, `order_baseline.csv`, `order_prioritized.csv`, `test_timing.csv`, `fault_results.csv`, `fault_summary.csv` and comparison figures.

## Study 2: Space sweep (50 cells)

10 cost weightings x 5 fault-placement tiers (`t1_highest` ... `t5_lowest`). Each tier is a separate build with 6 active mutants, one per fault depth, so tiers differ only in module cost. Four orderings are compared:

- **baseline**: mean of 30 seeded random module orders
- **strict**: modules sorted by cost
- **diversified**: 3:1:2 round-robin over cost terciles
- **interleaved**: geometrically widening test-level round-robin, modules visited by cost per ms

```bash
cmake -S . -B build_clean
cmake --build build_clean --config Debug
python scripts/benchmark_timing.py --build-dir build_clean --iterations 1000 --output results/space_congress/test_timing.csv
python scripts/run_experiment_sweep.py
```

The benchmark step can be skipped: `results/space_congress/test_timing.csv` holds the reference measurement. To redraw figures from the existing summary:

```bash
python scripts/run_experiment_sweep.py --figures-only
```

Mean improvement over the random baseline (TTFFD % / APFD pp):

| Fault tier | Strict | Diversified | Interleaved |
|------------|--------|-------------|-------------|
| t1_highest | +68.7 / +33.5 | +54.2 / +26.5 | +47.0 / +21.6 |
| t2_high | +14.9 / +5.8 | -8.4 / -4.6 | +24.6 / +9.5 |
| t3_mid | +3.5 / +2.4 | -3.2 / -1.6 | +23.7 / +11.6 |
| t4_low | -35.4 / -17.2 | -20.5 / -10.9 | +32.5 / +15.3 |
| t5_lowest | -81.2 / -37.5 | -35.6 / -17.6 | +6.4 / +3.2 |
| **All 50 cells** | **-5.9 / -2.6** | **-2.7 / -1.6** | **+26.9 / +12.2** |

Strict cost sorting pays off only when faults sit in high-cost modules. The interleaved ordering improves TTFFD in 49 of 50 cells and APFD in all 50.

Wasted project time, mean over 50 cells (72 h campaign):

| Ordering | WPT (cost-equivalent h) | Reduction vs baseline |
|----------|-------------------------|-----------------------|
| Baseline | 357.2 | - |
| Strict | 378.2 | -5.9% |
| Diversified | 368.3 | -3.1% |
| Interleaved | 265.1 | +25.8% |

WPT reduction by fault tier (mean of per-cell %): strict ranges from +68.9% (t1) to -78.7% (t5); interleaved stays positive in every tier (t1 +45.8%, t2 +22.7%, t3 +23.1%, t4 +30.7%, t5 +6.5%). Per-cell values are in the `wpt_h_*` and `latency_h_*` columns of `summary.csv`.

## Study 3: Automotive sweep (ISO 26262)

Same 50-cell design on 30 automotive modules (ASIL QM-D) whose 306 MC/DC vectors stand for proving-ground test-drive runs. On top of TTFFD and APFD it reports wasted project cost (USD) and field risk (expected fatalities and field cost of faults that escape a campaign cut short by the release date).

The precomputed inputs in `automotive/data/` and `results/automotive/test_timing.csv` are enough to run the sweep:

```bash
python scripts/run_automotive_sweep.py
python scripts/run_automotive_sweep.py --figures-only
```

Full regeneration from scratch:

```bash
python automotive/tools/generate_automotive.py
python automotive/tools/characterize_mutants.py
cmake -S automotive -B automotive/build_clean
cmake --build automotive/build_clean --config Debug
python scripts/benchmark_timing.py --build-dir automotive/build_clean --src-dir automotive/src --iterations 1000 --output results/automotive/test_timing.csv
python automotive/tools/measure_metrics.py --timing results/automotive/test_timing.csv
python scripts/run_automotive_sweep.py
```

Run the timing benchmark on AC power with sleep disabled.

Change versus the random baseline, mean over 50 cells (positive = better):

| Metric | Strict | Diversified | Interleaved |
|--------|--------|-------------|-------------|
| Mean TTFFD | -16.0% | -9.7% | +36.8% |
| APFD (relative) | -5.2% | -3.3% | +34.4% |
| Wasted project time (WPT) | -10.7% | -6.6% | +36.0% |
| Wasted project cost (WPC) | -10.7% | -6.6% | +36.0% |
| Expected fatalities | +42.7% | +24.5% | +38.6% |

Absolute values, mean over 50 cells:

| Ordering | WPT (cost-equivalent h) | WPC (million USD) |
|----------|-------------------------|-------------------|
| Baseline | 170.8 | 2.05 |
| Strict | 189.1 | 2.27 |
| Diversified | 182.1 | 2.19 |
| Interleaved | 109.3 | 1.31 |

Outputs: `summary.csv` (one row per cell), `faults.csv` (per-fault detail), `escape_curve.csv` and `figures/`.

## Cost model

```
cost = structural_weight * (w_cc*CC + w_nloc*NLOC + w_params*PARAMS + w_halstead*HALSTEAD)
     + dynamic_weight    * (w_time*TIME + w_calls*CALLS)
```

All metrics are min-max normalized per module. The study 1 default is 0.65 structural / 0.35 dynamic; the ten sweep weightings are listed in `WEIGHTINGS` in `scripts/run_experiment_sweep.py`.

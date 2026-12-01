"""Automotive experiment: 10 weightings x 5 fault tiers = 50 cells.

Same design, orderings and IAC metrics (TTFFD, APFD, wasted project time) as
run_experiment_sweep.py, applied to the 30 ISO 26262-rated automotive modules in
automotive/ whose MC/DC vectors are test-drive runs. Two metric families are added:

1. Wasted project cost (WPC, USD). The IAC WPT in money. Every campaign hour that
   runs while a fault is latent has to be driven again after the fix:

       WPC = r_eng * (1*T_analysis + 3*T_compile)                 pipeline
           + sum_i  10 * tau_i * r_drive                           campaign re-drive

   The re-verification multiplier is the IAC value 10 for every fault, not graded
   by ASIL: MC/DC is "++" only at ASIL D (ISO 26262-6 Table 9), so an MC/DC suite
   over mixed-ASIL software presumes the coexistence rule of ISO 26262-9 clause 6
   (no freedom from interference -> all elements developed to the highest ASIL).
   Re-verification rigour is then ASIL D everywhere. ASIL enters only through the
   consequence of an escaped fault, which follows the function's own hazard class.

   tau_i is fault i's latency on the campaign clock, the per-fault form of the IAC
   estimator (average of its time-based and position-based detection estimates),
   so mean_i(tau_i) equals the IAC latency L exactly.

2. Field risk. Under schedule pressure the release date can cut the campaign at
   any point. With the cut uniform over the campaign, fault i escapes to the field
   with probability P_i = tau_i / T_s. An escaped fault in an ASIL-X function
   causes expected fatalities  K_fleet * omega(X),  omega = p_E * p_C * p_S from the
   ISO 26262 class that defines X (S3 + E-class + C3). Monetised with the US DOT
   value of a statistical life plus the recall cost of the fleet:

       E[fatalities] = K_fleet * sum_i P_i * omega(ASIL_i)
       field cost    = sum_i P_i * (N_fleet * c_recall + VSL * K_fleet * omega(ASIL_i))

   K_fleet and the money rates are common factors: they set absolute numbers but
   cancel out of every percentage comparison between orderings.

Outputs
    results/automotive/cells/<tier>_<wNN>/  config, prioritized_modules, orders, fault_results
    results/automotive/summary.csv  one row per cell, all metrics x 4 orderings
    results/automotive/faults.csv   per-fault detail (ASIL, depth, tau, P_escape)
    results/automotive/escape_curve.csv  fatalities vs release cut-off, per ordering
    results/automotive/figures/fig_auto_*.pdf|svg

Usage
    python scripts/run_automotive_sweep.py
    python scripts/run_automotive_sweep.py --figures-only
"""

from __future__ import annotations

import itertools
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compute_cost import Weights, compute_costs  # noqa: E402
from run_experiment_sweep import (  # noqa: E402
    BASELINE_SEED, ESCAPE, N_BASELINE_PERMS, WEIGHTINGS, apfd, compute_ttffd, detect_faults,
    detection_latency, diversified_module_order, interleaved_test_order, mean_ttffd,
    reorder_by_modules, write_fault_results, write_order)

ROOT = Path(__file__).resolve().parent.parent
AUTO = ROOT / "automotive"
DATA = AUTO / "data"
RESULTS = ROOT / "results"
OUT_DIR = RESULTS / "automotive"
TIMING = OUT_DIR / "test_timing.csv"
CELL_DIR = OUT_DIR / "cells"
FIG_DIR = OUT_DIR / "figures"

STRATS = ("baseline", "prioritized", "diversified", "interleaved")
SHORT = dict(prioritized="strict", diversified="div", interleaved="int")
ANALYSIS_FREE = ("baseline",)
TIERS = ["t1_highest", "t2_high", "t3_mid", "t4_low", "t5_lowest"]
DEPTHS = [0, 1, 2, 3, 4, 5]

# ---------------------------------------------------------------------------
# Safety and money parameters. Sourced values are marked; the rest are stated
# assumptions. Every percentage result is invariant to R_DRIVE, R_ENG, N_FLEET,
# C_RECALL, VSL and K_FLEET (common factors); only the ASIL ladder below shapes it.
# ---------------------------------------------------------------------------
ASILS = ["QM", "A", "B", "C", "D"]
# ISO 26262-3 class probabilities (lower bounds of each class):
#   E4 > 10 %, E3 1-10 %, E2 0.1-1 %, E1 < 0.1 % of operating time;
#   C3: > 10 % of drivers cannot avoid harm; S3: life-threatening / fatal.
# Representative class triple per ASIL: D=S3E4C3, C=S3E3C3, B=S3E2C3, A=S3E1C3.
P_E = dict(E4=0.1, E3=0.01, E2=0.001, E1=0.0001)
P_C3 = 0.1
P_S3_FATAL = 0.1                    # assumption: fatal share of S3 outcomes
OMEGA = dict(QM=0.0, A=P_E["E1"] * P_C3 * P_S3_FATAL, B=P_E["E2"] * P_C3 * P_S3_FATAL,
             C=P_E["E3"] * P_C3 * P_S3_FATAL, D=P_E["E4"] * P_C3 * P_S3_FATAL)
N_FLEET = 100_000                   # vehicles of one model year (assumption)
H_VEH_YEAR = 300.0                  # driving hours per vehicle-year (assumption)
FIELD_YEARS = 1.0                   # escape -> recall/OTA fix (assumption)
LAMBDA_ACT = 1.0e-5                 # hazardous activations per situation-hour (assumption)
K_FLEET = N_FLEET * H_VEH_YEAR * FIELD_YEARS * LAMBDA_ACT
VSL_USD = 13.7e6                    # US DOT 2024 value of a statistical life
C_RECALL_USD = 500.0                # per vehicle, dealer-visit software recall (Sibros: $300-500)
R_DRIVE_USD_H = 2000.0              # proving-ground hour: prototype, crew, track (assumption)
R_ENG_USD_H = 120.0                 # loaded engineering hour (assumption)

CUTS = np.linspace(0.0, 1.0, 101)   # release cut-off grid, fraction of campaign


def load_catalog() -> pd.DataFrame:
    return pd.read_csv(DATA / "module_catalog.csv").set_index("module")


def load_timing() -> Dict[Tuple[str, int], float]:
    df = pd.read_csv(TIMING)
    return {(str(r.module), int(r.test_idx)): float(r.avg_time_ms) for r in df.itertuples()}


def costs(weights: dict) -> pd.DataFrame:
    return compute_costs(DATA / "static_metrics.csv", DATA / "dynamic_metrics.csv",
                         Weights(**weights))


def joint_depths(mods: List[str], macros: List[str]) -> List[int]:
    """First failing vector of each seeded module when all of the tier's mutants are
    active together (gcc, same probe as characterize_mutants.py)."""
    srcs = [str(p) for p in sorted((AUTO / "src").glob("*.c"))]
    defs = [f"-D{m}" for m in macros]
    out = []
    with tempfile.TemporaryDirectory() as td:
        for mod in mods:
            exe = Path(td) / f"t_{mod[:-2]}.exe"
            subprocess.run(["gcc", "-O0", "-I", str(AUTO / "include"), *defs, "-o", str(exe),
                            str(AUTO / "tests" / f"test_{mod}")] + srcs, check=True)
            idx = 0
            while (rc := subprocess.run([str(exe), str(idx)], capture_output=True).returncode) == 0:
                idx += 1
            out.append(idx if rc == 1 else -1)
    return out


def define_tiers(cat: pd.DataFrame) -> Dict[str, List[str]]:
    """Cost sextiles of the w01 ranking; d-th most expensive module of a tier hosts
    depth d. Every module admits depths 0..5 in isolation (characterize_mutants.py).
    When a tier seeds both a caller and its callee, the two mutants can mask each
    other; the depth-to-module assignment is then the permutation closest to the
    rank rule (fewest displaced modules) whose joint depths are exactly 0..5, so the
    tier keeps its depth multiset."""
    ranked = costs(WEIGHTINGS[0][1])["module"].tolist()
    depths = pd.read_csv(DATA / "mutant_depths.csv")
    scen = {}
    for t, tier in enumerate(TIERS):
        mods = ranked[6 * t: 6 * t + 6]
        perms = sorted(itertools.permutations(DEPTHS),
                       key=lambda p: sum(a != b for a, b in zip(p, DEPTHS)))
        for perm in perms:
            macros = []
            for d, mod in zip(perm, mods):
                row = depths[(depths.module == mod) & (depths.depth == d)]
                assert len(row) == 1, (mod, d)
                macros.append(f"MUT_{mod[:-2].upper()}={int(row.decision.iloc[0])}")
            if joint_depths(mods, macros) == list(perm):
                break
        else:
            raise RuntimeError(f"{tier}: no depth assignment survives mutant interaction")
        if list(perm) != DEPTHS:
            print(f"  [{tier}] mutant interaction: depth assignment {list(perm)}")
        scen[tier] = macros
    return scen


def seeded(macros: List[str]) -> List[str]:
    return [m[len("MUT_"):m.index("=")].lower() + ".c" for m in macros]


def build(tier: str, macros: List[str]) -> Tuple[Path, float]:
    bd = AUTO / f"build_scn_{tier}"
    t0 = time.perf_counter()
    subprocess.run(["cmake", "-S", str(AUTO), "-B", str(bd), f"-DMUTANTS={';'.join(macros)}"],
                   check=True, capture_output=True)
    subprocess.run(["cmake", "--build", str(bd), "--config", "Debug"], check=True,
                   capture_output=True)
    return bd, (time.perf_counter() - t0) * 1000.0


def baseline_perms(order, det, timing) -> List[List[dict]]:
    """Same 30 seeded random module orders as baseline_mean_rows, kept individually
    so that non-linear quantities (the release cut-off curve) can be averaged."""
    modules = sorted(dict.fromkeys(m for m, _ in order))
    rng = np.random.default_rng(BASELINE_SEED)
    return [compute_ttffd(reorder_by_modules(order, [str(m) for m in rng.permutation(modules)]),
                          det, timing) for _ in range(N_BASELINE_PERMS)]


def mean_rows(perms: List[List[dict]]) -> List[dict]:
    acc: Dict[str, dict] = {}
    for rows in perms:
        for r in rows:
            a = acc.setdefault(r["module"], dict(r, ttffd_time_ms=0.0, test_order_idx=0.0))
            a["ttffd_time_ms"] += r["ttffd_time_ms"] / len(perms)
            a["test_order_idx"] += r["test_order_idx"] / len(perms)
    return list(acc.values())


def tau_hours(rows: List[dict], n: int, t_suite: float, k: float) -> Dict[str, float]:
    """Per-fault latency on the campaign clock (h): mean of the time-based estimate
    and the position-based estimate. Averaging over faults reproduces the IAC L."""
    return {r["module"]: 0.5 * (r["ttffd_time_ms"] + (r["test_order_idx"] + 0.5) / n * t_suite)
            * k / 3.6e6 for r in rows if r["detected"] == 1}


def score(tag, rows, n, t_suite, k, T_s_h, asil, t_an, t_comp) -> dict:
    tt = mean_ttffd(rows)
    ap = apfd(rows, n)
    lat_h = detection_latency(tt, ap, t_suite) * k / 3.6e6
    an = 0.0 if tag in ANALYSIS_FREE else t_an
    pipe_ms = ESCAPE["analysis"] * an + ESCAPE["compile"] * t_comp
    tau = tau_hours(rows, n, t_suite, k)
    p = {m: min(1.0, t / T_s_h) for m, t in tau.items()}
    pipe_usd = R_ENG_USD_H * pipe_ms / 3.6e6
    wpc = pipe_usd + R_DRIVE_USD_H * sum(ESCAPE["running"] * t for t in tau.values())
    fat = K_FLEET * sum(p[m] * OMEGA[asil[m]] for m in p)
    field = sum(p[m] * (N_FLEET * C_RECALL_USD + VSL_USD * K_FLEET * OMEGA[asil[m]]) for m in p)
    return {f"ttffd_ms_{tag}": tt, f"apfd_{tag}": ap, f"latency_h_{tag}": lat_h,
            f"wpt_h_{tag}": (pipe_ms + ESCAPE["running"] * lat_h * 3.6e6) / 3.6e6,
            f"wpc_musd_{tag}": wpc / 1e6,
            f"esc_faults_{tag}": sum(p.values()), f"fatalities_{tag}": fat,
            f"field_musd_{tag}": field / 1e6, f"total_musd_{tag}": (wpc + field) / 1e6}


def escape_curve(perm_rows: List[List[dict]], n, t_suite, k, T_s_h, asil) -> np.ndarray:
    """Expected fatalities if the campaign is cut at each fraction in CUTS."""
    out = np.zeros_like(CUTS)
    for rows in perm_rows:
        for m, t in tau_hours(rows, n, t_suite, k).items():
            out += K_FLEET * OMEGA[asil[m]] * (t > CUTS * T_s_h)
    return out / len(perm_rows)


def main() -> None:
    cat = load_catalog()
    asil = cat["asil"].to_dict()
    timing = load_timing()
    t_suite = sum(timing.values())
    n_vec = cat["n_vectors"].to_dict()
    T_s_h = float((cat["maneuver_min"] * cat["n_vectors"]).sum()) / 60.0   # campaign hours
    k = T_s_h * 3.6e6 / t_suite
    phase = json.loads((DATA / "phase_times.json").read_text())
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    scen = define_tiers(cat)
    print(f"Suite {t_suite:.0f} ms host | campaign {T_s_h:.1f} h of test driving | k = {k:.0f}")
    detections, comp_ms = {}, []
    for tier, macros in scen.items():
        bd, ms = build(tier, macros)
        comp_ms.append(ms)
        raw = detect_faults(bd)
        sd = seeded(macros)
        detections[tier] = {m: i for m, i in raw.items() if m in sd}
        prof = [detections[tier].get(m) for m in sd]
        assert sorted(prof) == DEPTHS, (tier, prof)
        print(f"  [{tier:10}] depths {prof}  ASIL {[asil[m] for m in sd]}  "
              f"({len(raw) - len(sd)} propagated, excluded)  build {ms / 1000:.1f} s")
    t_comp = float(np.mean(comp_ms))

    # Analysis phase = lizard + gcov (measured by measure_metrics.py) + cost/order.
    t0 = time.perf_counter()
    costs(WEIGHTINGS[0][1])
    t_an = phase["lizard_ms"] + phase["gcov_dynamic_ms"] + (time.perf_counter() - t0) * 1000.0

    rows_out, fault_rows, curves = [], [], []
    for wname, weights in WEIGHTINGS:
        for tier in TIERS:
            sample = CELL_DIR / f"{tier}_{wname.split('_')[0]}"
            sample.mkdir(parents=True, exist_ok=True)
            (sample / "config.yaml").write_text(yaml.safe_dump({"weights": weights}, sort_keys=False),
                                                encoding="utf-8")
            pm = costs(weights)
            pm.to_csv(sample / "prioritized_modules.csv", index=False)
            cost_sorted = pm["module"].tolist()
            prio = [(m, i) for m in cost_sorted for i in range(n_vec[m])]
            div = reorder_by_modules(prio, diversified_module_order(cost_sorted))
            cmap = dict(zip(pm.module, pm.cost))
            mt = {m: np.mean([timing[(m, i)] for i in range(n_vec[m])]) for m in cost_sorted}
            dens = sorted(cost_sorted, key=lambda m: cmap[m] / mt[m], reverse=True)
            inter = interleaved_test_order(prio, dens)
            for name, o in (("prioritized", prio), ("diversified", div), ("interleaved", inter)):
                write_order(sample / f"order_{name}.csv", o)

            det = detections[tier]
            perms = baseline_perms(prio, det, timing)
            rows = dict(baseline=mean_rows(perms), prioritized=compute_ttffd(prio, det, timing),
                        diversified=compute_ttffd(div, det, timing),
                        interleaved=compute_ttffd(inter, det, timing))
            write_fault_results(sample / "fault_results.csv", rows["baseline"],
                                rows["prioritized"], rows["diversified"], rows["interleaved"])
            n = len(prio)
            rec = dict(scenario=tier, weighting=wname, t_suite_ms=t_suite, campaign_h=T_s_h,
                       t_analysis_ms=t_an, t_compile_ms=t_comp)
            for tag in STRATS:
                rec.update(score(tag, [r for r in rows[tag] if r["module"] in det], n, t_suite,
                                 k, T_s_h, asil, t_an, t_comp))
                tau = tau_hours([r for r in rows[tag] if r["module"] in det], n, t_suite, k)
                for m, t in tau.items():
                    fault_rows.append(dict(scenario=tier, weighting=wname, strategy=tag, module=m,
                                           asil=asil[m], depth=det[m], tau_h=t,
                                           p_escape=min(1.0, t / T_s_h)))
                pr = perms if tag == "baseline" else [rows[tag]]
                pr = [[r for r in rr if r["module"] in det] for rr in pr]
                curves.append(pd.DataFrame(dict(scenario=tier, weighting=wname, strategy=tag,
                                                cut=CUTS, fatalities=escape_curve(
                                                    pr, n, t_suite, k, T_s_h, asil))))
            for base in ("ttffd_ms", "latency_h", "wpt_h", "wpc_musd",
                         "esc_faults", "fatalities", "field_musd", "total_musd"):
                ref = rec[f"{base}_baseline"]
                for tag, sh in SHORT.items():
                    rec[f"{base}_{sh}_red_pct"] = 100.0 * (ref - rec[f"{base}_{tag}"]) / ref if ref else 0.0
            for tag, sh in SHORT.items():
                rec[f"apfd_{sh}_imp_pct"] = 100.0 * (rec[f"apfd_{tag}"] - rec["apfd_baseline"]) / rec["apfd_baseline"]
            rows_out.append(rec)
            print(f"  {tier:10} {wname:16} TTFFD int {rec['ttffd_ms_int_red_pct']:+6.1f}%  "
                  f"WPC int {rec['wpc_musd_int_red_pct']:+6.1f}%  "
                  f"fatal int {rec['fatalities_int_red_pct']:+6.1f}%")

    summary = pd.DataFrame(rows_out)
    summary.to_csv(OUT_DIR / "summary.csv", index=False)
    pd.DataFrame(fault_rows).to_csv(OUT_DIR / "faults.csv", index=False)
    pd.concat(curves).to_csv(OUT_DIR / "escape_curve.csv", index=False)
    (OUT_DIR / "scenarios.json").write_text(json.dumps(scen, indent=2))
    print(f"Wrote {OUT_DIR / 'summary.csv'}")
    make_figures()


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures() -> None:
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(ROOT))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    from analysis.generate_paper_figures import (IEEE_COLUMN_WIDTH_PT, IEEE_TEXT_WIDTH_PT,
                                                 save_figure, set_size)

    s = pd.read_csv(OUT_DIR / "summary.csv")
    curve = pd.read_csv(OUT_DIR / "escape_curve.csv")
    cat = load_catalog()
    scen = json.loads((OUT_DIR / "scenarios.json").read_text())
    for old in OUT_DIR.glob("fig_auto_*"):
        old.unlink()

    SER = [("Baseline (random order)", "#C9C9C9", "", "baseline"),
           ("Risk-diversified", "#E69F00", "//", "diversified"),
           ("Time-density interleaved", "#009E73", "..", "interleaved")]
    legend = [mpatches.Patch(facecolor=c, hatch=h, edgecolor="#222222", linewidth=0.5, label=l)
              for l, c, h, _ in SER]
    GOOD, BAD = "#1A7F37", "#B42318"
    weights = [w for w, _ in WEIGHTINGS]
    wl = [w.split("_")[0].upper() for w in weights]
    tl = ["T1\nhighest", "T2", "T3", "T4", "T5\nlowest"]
    XT = "Fault placement (module cost tier)"
    XW = "Weight Configuration"

    # (metric column stem, improvement form, y label)
    METRICS = [("ttffd_ms", "red", "Mean TTFFD (ms)"),
               ("apfd", "imp", "APFD (%)"),
               ("latency_h", "red", "Wasted Project Time (h)"),
               ("wpc_musd", "red", "Wasted Project Cost (M USD)"),
               ("fatalities", "red", "Expected fatalities")]

    def bars(fig, ax, key, groups, glabels, stem, form, ylabel, xlabel, wide):
        x = np.arange(len(groups)); w = 0.28
        peak = 0.0
        for j, (_, c, h, tag) in enumerate(SER):
            off = (j - 1) * w
            vals = [s[s[key] == g][f"{stem}_{tag}"].mean() for g in groups]
            ax.bar(x + off, vals, w, color=c, hatch=h, edgecolor="black", linewidth=0.5)
            peak = max(peak, max(vals))
            if tag == "baseline":
                continue
            col = f"{stem}_{SHORT[tag]}_{'imp' if form == 'imp' else 'red'}_pct"
            for xi, v, g in zip(x + off, vals, groups):
                imp = s[s[key] == g][col].mean()
                ax.text(xi, v, f" {imp:+.1f}%", rotation=90, ha="center", va="bottom",
                        fontsize=4.5 if wide else 5.5, fontweight="bold",
                        color=GOOD if imp >= 0 else BAD)
        ax.set_ylim(0, peak * 1.45)
        ax.set_xticks(x)
        ax.set_xticklabels(glabels, fontsize=5 if wide else 6, rotation=45 if wide else 0,
                           ha="right" if wide else "center")
        ax.set_ylabel(ylabel, fontsize=7); ax.set_xlabel(xlabel, fontsize=7)
        ax.tick_params(axis="y", labelsize=6)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    for tag, wpt in (("1col", IEEE_COLUMN_WIDTH_PT), ("2col", IEEE_TEXT_WIDTH_PT)):
        asp = 0.80 if tag == "1col" else 0.50
        for stem, form, ylab in METRICS:
            for key, groups, gl, xl, nm in (("scenario", TIERS, tl, XT, "tier"),
                                            ("weighting", weights, wl, XW, "weighting")):
                fig, ax = plt.subplots(figsize=set_size(wpt, aspect_ratio=asp))
                bars(fig, ax, key, groups, gl, stem, form, ylab, xl, key == "weighting")
                ax.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3,
                          fontsize=6, frameon=False, handlelength=1.4, columnspacing=1.2)
                plt.tight_layout()
                save_figure(fig, FIG_DIR / f"fig_auto_{stem}_{nm}_{tag}"); plt.close(fig)

        # Release cut-off: expected fatalities if the campaign stops at x % complete.
        fig, ax = plt.subplots(figsize=set_size(wpt, aspect_ratio=asp))
        mc = curve.groupby(["strategy", "cut"]).fatalities.mean().reset_index()
        for (lbl, c, _, st), ls in zip(SER, ("-", "--", "-")):
            d = mc[mc.strategy == st]
            ax.plot(100 * d.cut, d.fatalities, ls, color="#666666" if st == "baseline" else c,
                    linewidth=1.2, label=lbl)
        ax.set_xlabel("Campaign completed at release (%)", fontsize=7)
        ax.set_ylabel("Expected fatalities from escaped faults", fontsize=7)
        ax.tick_params(labelsize=6)
        ax.legend(fontsize=6, frameon=False)
        ax.set_xlim(0, 100); ax.set_ylim(0, None)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, FIG_DIR / f"fig_auto_escape_curve_{tag}"); plt.close(fig)

        # ASIL composition of the seeded faults per tier.
        fig, ax = plt.subplots(figsize=set_size(wpt, aspect_ratio=asp))
        acol = dict(QM="#F0F0F0", A="#C6DBEF", B="#6BAED6", C="#2171B5", D="#08306B")
        bottom = np.zeros(len(TIERS))
        for a in ASILS:
            cnt = np.array([sum(cat.loc[m[4:m.index('=')].lower() + ".c", "asil"] == a
                                for m in scen[t]) for t in TIERS], dtype=float)
            ax.bar(np.arange(len(TIERS)), cnt, 0.6, bottom=bottom, color=acol[a],
                   edgecolor="black", linewidth=0.5, label=f"ASIL {a}" if a != "QM" else "QM")
            bottom += cnt
        ax.set_xticks(np.arange(len(TIERS))); ax.set_xticklabels(tl, fontsize=6)
        ax.set_ylabel("Seeded faults", fontsize=7); ax.set_xlabel(XT, fontsize=7)
        ax.tick_params(axis="y", labelsize=6)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=5, fontsize=6, frameon=False)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        plt.tight_layout(); save_figure(fig, FIG_DIR / f"fig_auto_tier_asil_{tag}"); plt.close(fig)

    # All five metrics, tier (left) and weighting (right), full text width.
    fig, axes = plt.subplots(5, 2, figsize=set_size(IEEE_TEXT_WIDTH_PT, aspect_ratio=1.6))
    for i, (stem, form, ylab) in enumerate(METRICS):
        bars(fig, axes[i][0], "scenario", TIERS, tl, stem, form, ylab, XT, False)
        bars(fig, axes[i][1], "weighting", weights, wl, stem, form, ylab, XW, True)
        for j in range(2):
            axes[i][j].text(-0.02, 1.04, f"({chr(97 + 2 * i + j)})", transform=axes[i][j].transAxes,
                            fontsize=8, fontweight="bold", ha="right", va="bottom")
    fig.legend(handles=legend, loc="upper center", ncol=3, fontsize=6.5, frameon=False,
               bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    save_figure(fig, FIG_DIR / "fig_auto_all_results"); plt.close(fig)
    print(f"Wrote automotive figures to {FIG_DIR}")


if __name__ == "__main__":
    if "--figures-only" in sys.argv:
        make_figures()
    else:
        main()

"""Generate publication-quality vector figures for IEEE paper.

Creates PDF and SVG figures suitable for LaTeX inclusion:
1. APFD comparison across weight configurations
2. Detection index improvement bar chart
3. Cumulative fault detection curves
4. Cost model correlation scatter plot
5. Module complexity distribution

IEEE Double-Column Format:
- Column width: 3.5 inches (252 pt)
- Text width (full page): 7.16 inches (516 pt)
- Recommended figure fonts: 8-10pt
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.transforms import Bbox
import numpy as np
import pandas as pd
import yaml

# =============================================================================
# IEEE DOUBLE-COLUMN FORMAT CONSTANTS
# =============================================================================
# IEEE column width: 3.5 inches = 252 pt
# IEEE text width (two columns): 7.16 inches = 516 pt
# Golden ratio for aesthetic height
IEEE_COLUMN_WIDTH_PT = 252.0
IEEE_TEXT_WIDTH_PT = 516.0
INCHES_PER_PT = 1.0 / 72.27
GOLDEN_RATIO = (5**0.5 - 1) / 2  # ~0.618


def set_size(width_pt: float = IEEE_COLUMN_WIDTH_PT, 
             fraction: float = 1.0, 
             aspect_ratio: float = None) -> tuple:
    """Calculate figure dimensions to avoid scaling in LaTeX.
    
    Parameters
    ----------
    width_pt : float
        Document width in points (default: IEEE column width)
    fraction : float
        Fraction of width to use (default: 1.0 = full column)
    aspect_ratio : float, optional
        Height/width ratio. If None, uses golden ratio.
    
    Returns
    -------
    tuple
        (width_inches, height_inches)
    """
    fig_width_pt = width_pt * fraction
    fig_width_in = fig_width_pt * INCHES_PER_PT
    
    if aspect_ratio is None:
        aspect_ratio = GOLDEN_RATIO
    
    fig_height_in = fig_width_in * aspect_ratio
    
    return (fig_width_in, fig_height_in)


# IEEE publication-quality rcParams
plt.rcParams.update({
    # Font settings - clean sans-serif (Arial/Helvetica are IEEE-approved).
    # Upright by default, so axis labels and tier sub-labels never render italic.
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans', 'Liberation Sans'],
    'font.style': 'normal',
    'font.size': 8,
    
    # Axes and labels - IEEE recommends 8-10pt
    'axes.labelsize': 9,
    'axes.titlesize': 9,
    'axes.titleweight': 'normal',
    'axes.labelweight': 'normal',
    'axes.linewidth': 0.6,
    'axes.spines.top': True,
    'axes.spines.right': True,
    
    # Tick labels
    'xtick.labelsize': 8,
    'ytick.labelsize': 8,
    'xtick.major.width': 0.6,
    'ytick.major.width': 0.6,
    'xtick.minor.width': 0.4,
    'ytick.minor.width': 0.4,
    'xtick.major.size': 3,
    'ytick.major.size': 3,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    
    # Legend - smaller for IEEE
    'legend.fontsize': 7,
    'legend.frameon': True,
    'legend.framealpha': 0.9,
    'legend.edgecolor': '0.8',
    'legend.fancybox': False,
    'legend.handlelength': 1.5,
    'legend.handletextpad': 0.4,
    'legend.columnspacing': 1.0,
    'legend.labelspacing': 0.3,
    
    # Lines and markers
    'lines.linewidth': 1.0,
    'lines.markersize': 4,
    'patch.linewidth': 0.5,
    
    # Grid - subtle
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.linewidth': 0.4,
    'grid.linestyle': '--',
    
    # Figure settings
    'figure.dpi': 150,
    'savefig.dpi': 600,  # High DPI for publication
    'savefig.format': 'pdf',
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.02,
    
    # Text rendering
    'text.usetex': False,  # Set True if LaTeX available
    'mathtext.fontset': 'dejavusans',  # sans math to match the sans body font
})

# Academic color palette (colorblind-friendly)
COLORS = {
    'blue': '#0072B2',
    'orange': '#D55E00',
    'green': '#009E73',
    'red': '#CC79A7',
    'yellow': '#F0E442',
    'cyan': '#56B4E9',
    'gray': '#999999',
    'black': '#000000',
}

# Paths
ROOT = Path(__file__).parent.parent
RESULTS_DIR = ROOT / "results"
APFD_BBOX_INCHES = Bbox.from_bounds(0, 0, 3.395, 2.700)


def save_figure(fig: plt.Figure, base_path: Path, bbox_inches=None, pad_inches: float = 0.02) -> None:
    """Save figure in both PDF and SVG formats."""
    # Save PDF
    pdf_path = base_path.with_suffix('.pdf')
    fig.savefig(pdf_path, format='pdf', bbox_inches=bbox_inches or 'tight', pad_inches=pad_inches)
    print(f"  [OK] PDF: {pdf_path.name}")
    
    # Save SVG
    svg_path = base_path.with_suffix('.svg')
    fig.savefig(svg_path, format='svg', bbox_inches=bbox_inches or 'tight', pad_inches=pad_inches)
    print(f"  [OK] SVG: {svg_path.name}")


def load_all_samples() -> Dict[str, Dict]:
    """Load data from all sample directories.
    
    Note: Samples 01-09 are from the legacy project and are excluded
    from figure generation. Their results are preserved on disk.
    """
    # Legacy samples to exclude from figures (old logic*.c project)
    LEGACY_SAMPLES = {
        'sample_01_baseline_weights', 'sample_02_cc_only',
        'sample_03_halstead_only', 'sample_04_time_heavy',
        'sample_05_equal_weights', 'sample_06_low_cc_mutants',
        'sample_07_medium_cc_mutants', 'sample_08_mixed_cc_mutants',
        'sample_09_high_cc_mutants',
    }
    
    samples = {}
    for sample_dir in sorted(RESULTS_DIR.glob("sample_*")):
        sample_name = sample_dir.name
        
        # Skip legacy samples (01-09)
        if sample_name in LEGACY_SAMPLES:
            continue
        try:
            # Load config
            config = yaml.safe_load((sample_dir / "config.yaml").read_text())
            
            # Load fault results
            fault_df = pd.read_csv(sample_dir / "fault_results.csv")
            
            # Load prioritized modules
            modules_df = pd.read_csv(sample_dir / "prioritized_modules.csv")
            
            # Determine the time column (ttffd_time_ms for new data, total_time_ms for legacy)
            time_col = 'ttffd_time_ms' if 'ttffd_time_ms' in fault_df.columns else 'total_time_ms'
            
            # Calculate metrics using wall-clock time
            baseline = fault_df[(fault_df['strategy'] == 'baseline') & (fault_df['detected'] == 1)]
            prioritized = fault_df[(fault_df['strategy'] == 'prioritized') & (fault_df['detected'] == 1)]
            
            baseline_idx = baseline['test_order_idx'].mean() if len(baseline) > 0 else 0
            prioritized_idx = prioritized['test_order_idx'].mean() if len(prioritized) > 0 else 0
            
            baseline_time = baseline[time_col].mean() if len(baseline) > 0 else 0
            prioritized_time = prioritized[time_col].mean() if len(prioritized) > 0 else 0
            
            # Improvement based on wall-clock time
            improvement = (baseline_time - prioritized_time) / baseline_time * 100 if baseline_time > 0 else 0
            
            samples[sample_name] = {
                'config': config,
                'fault_df': fault_df,
                'modules_df': modules_df,
                'baseline_idx': baseline_idx,
                'prioritized_idx': prioritized_idx,
                'baseline_time': baseline_time,
                'prioritized_time': prioritized_time,
                'improvement': improvement,
                'weights': config['weights'],
                'time_col': time_col,
            }
        except Exception as e:
            print(f"Warning: Could not load {sample_name}: {e}")
    
    return samples


def calculate_apfd(fault_df: pd.DataFrame, strategy: str, total_tests: int = 171) -> float:
    """Calculate Average Percentage of Faults Detected (APFD).
    
    APFD = 1 - (sum of test positions for detected faults) / (n * m) + 1/(2n)
    where n = total tests, m = total faults
    """
    detected = fault_df[(fault_df['strategy'] == strategy) & (fault_df['detected'] == 1)]
    if len(detected) == 0:
        return 0.0
    
    positions = detected['test_order_idx'].values + 1  # 1-indexed
    m = len(detected)  # number of faults detected
    n = total_tests
    
    apfd = 1 - (sum(positions) / (n * m)) + (1 / (2 * n))
    return apfd * 100  # Return as percentage


def fig1_weight_comparison(samples: Dict, output_path: Path) -> None:
    """Figure 1: Bar chart comparing improvement across weight configurations."""
    fig, ax = plt.subplots(figsize=set_size(IEEE_COLUMN_WIDTH_PT, aspect_ratio=0.7))
    
    # Prepare data
    labels = ['S1\nBaseline', 'S2\nCC-Only', 'S3\nHalstead', 'S4\nTime', 'S5\nEqual']
    improvements = []
    
    sample_order = [
        'sample_01_baseline_weights',
        'sample_02_cc_only', 
        'sample_03_halstead_only',
        'sample_04_time_heavy',
        'sample_05_equal_weights',
    ]
    
    for name in sample_order:
        if name in samples:
            improvements.append(samples[name]['improvement'])
        else:
            improvements.append(0)
    
    x = np.arange(len(labels))
    
    # Use academic color palette
    colors = [COLORS['green'], COLORS['blue'], COLORS['orange'], 
              COLORS['red'], COLORS['cyan']]
    
    bars = ax.bar(x, improvements, color=colors, edgecolor='black', 
                  linewidth=0.5, width=0.7)
    
    # Add value labels on bars
    for bar, imp in zip(bars, improvements):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.5,
                f'{imp:.1f}%', ha='center', va='bottom', fontsize=7)
    
    ax.set_ylabel('TTFFD Improvement (%)')
    ax.set_xlabel('Weight Configuration')
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylim(0, 85)
    
    # Mean line with legend outside plot area
    mean_val = np.mean(improvements)
    ax.axhline(y=mean_val, color=COLORS['red'], linestyle='--', 
               linewidth=0.8, label=f'Mean = {mean_val:.1f}%')
    
    # Legend below x-axis label, outside plot
    ax.legend(loc='upper right', fontsize=7, framealpha=0.9)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()


def fig2_apfd_comparison(samples: Dict, output_path: Path) -> None:
    """Figure 2: APFD comparison between baseline and prioritized strategies."""
    # Dynamically get all sample names from the loaded samples, sorted by name
    sample_order = sorted(list(samples.keys()))
    num_samples = len(sample_order)
    
    # Adjust figure width dynamically if there are many samples
    width_ratio = max(1.0, num_samples / 9.0)
    fig, ax = plt.subplots(figsize=set_size(IEEE_TEXT_WIDTH_PT * width_ratio, aspect_ratio=0.42 / width_ratio))
    
    x = np.arange(num_samples)
    width = 0.35
    
    apfd_baseline = []
    apfd_prioritized = []
    
    for name in sample_order:
        if name in samples:
            fault_df = samples[name]['fault_df']
            apfd_baseline.append(calculate_apfd(fault_df, 'baseline'))
            apfd_prioritized.append(calculate_apfd(fault_df, 'prioritized'))
        else:
            apfd_baseline.append(0)
            apfd_prioritized.append(0)
    
    # Use same colors as TTFFD figure
    bars1 = ax.bar(x - width/2, apfd_baseline, width, label='Baseline', 
                   color='#d9d9d9', edgecolor='#666666', linewidth=0.5)
    bars2 = ax.bar(x + width/2, apfd_prioritized, width, label='Prioritized',
                   color='#a6bddb', edgecolor='#666666', linewidth=0.5)
    
    # Add improvement % annotations on bars (same as TTFFD figure)
    for i, (bar, b_val, p_val) in enumerate(zip(bars2, apfd_baseline, apfd_prioritized)):
        if b_val != 0 or p_val != 0:
            imp = p_val - b_val
            ypos = bar.get_height() + 1.5
            color = '#006400' if imp > 0 else '#8B0000'
            sign = '+' if imp > 0 else ''
            ax.text(bar.get_x() + bar.get_width()/2, ypos, f'{sign}{imp:.1f}%', 
                    ha='center', va='bottom', fontsize=5, fontweight='bold', color=color)
    
    ax.set_ylabel('APFD (%)')
    ax.set_xlabel('Configuration')
    ax.set_title(f'APFD: All {num_samples} Configurations')
    ax.set_xticks(x)
    ax.set_ylim(0, 110)
    
    import re
    labels = []
    for n in sample_order:
        match = re.match(r'sample_0*(\d+)(_.*)?', n)
        if match:
            labels.append(f"S{match.group(1)}")
        else:
            labels.append(n)
            
    ax.set_xticklabels(labels, fontsize=7, rotation=45, ha='right')
    
    # Legend outside the data area (same position as TTFFD figure)
    ax.legend(loc='lower left', bbox_to_anchor=(1.01, 0.02), fontsize=6, framealpha=0.9)
    
    # Hide top/right spines (same as TTFFD figure)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()



def fig3_cumulative_detection(samples: Dict, output_path: Path) -> None:
    """Figure 3: Cumulative fault detection curves."""
    fig, ax = plt.subplots(figsize=set_size(IEEE_COLUMN_WIDTH_PT, aspect_ratio=0.75))
    
    # Use sample_03 (best performer) for demonstration
    sample = samples.get('sample_03_halstead_only', list(samples.values())[0])
    fault_df = sample['fault_df']
    
    total_tests = 171
    total_faults = 4
    
    # Baseline cumulative
    baseline = fault_df[(fault_df['strategy'] == 'baseline') & (fault_df['detected'] == 1)]
    baseline_positions = sorted(baseline['test_order_idx'].values)
    
    # Prioritized cumulative  
    prioritized = fault_df[(fault_df['strategy'] == 'prioritized') & (fault_df['detected'] == 1)]
    prioritized_positions = sorted(prioritized['test_order_idx'].values)
    
    # Create cumulative curves
    x_baseline = [0] + list(baseline_positions) + [total_tests]
    y_baseline = [0] + list(range(1, len(baseline_positions) + 1)) + [len(baseline_positions)]
    
    x_prioritized = [0] + list(prioritized_positions) + [total_tests]
    y_prioritized = [0] + list(range(1, len(prioritized_positions) + 1)) + [len(prioritized_positions)]
    
    # Normalize to percentage
    y_baseline = [y / total_faults * 100 for y in y_baseline]
    y_prioritized = [y / total_faults * 100 for y in y_prioritized]
    x_baseline = [x / total_tests * 100 for x in x_baseline]
    x_prioritized = [x / total_tests * 100 for x in x_prioritized]
    
    # Plot curves
    ax.step(x_baseline, y_baseline, where='post', label='Baseline', 
            color=COLORS['orange'], linewidth=1.2)
    ax.step(x_prioritized, y_prioritized, where='post', label='Prioritized',
            color=COLORS['green'], linewidth=1.2)
    
    # Ideal line (diagonal)
    ax.plot([0, 100], [0, 100], color=COLORS['gray'], linestyle=':', 
            linewidth=0.8, label='Optimal')
    
    # Shade area between curves
    ax.fill_between(x_prioritized, y_prioritized, 
                    np.interp(x_prioritized, x_baseline, y_baseline),
                    alpha=0.15, color=COLORS['green'])
    
    ax.set_xlabel('Test Suite Executed (%)')
    ax.set_ylabel('Faults Detected (%)')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 105)
    
    # Legend in lower right (where there's empty space)
    ax.legend(loc='lower right', fontsize=7, framealpha=0.9)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()


def fig4_cc_cost_correlation(samples: Dict, output_path: Path) -> None:
    """Figure 4: Scatter plot showing CC vs Cost Score correlation."""
    fig, ax = plt.subplots(figsize=set_size(IEEE_COLUMN_WIDTH_PT, aspect_ratio=0.75))
    
    # Use baseline sample
    sample = samples.get('sample_01_baseline_weights', list(samples.values())[0])
    modules_df = sample['modules_df']
    
    cc = modules_df['cc'].values
    cost = modules_df['cost'].values
    
    # Color by whether module has fault
    fault_modules = ['adcs_safe_mode.c', 'comm_packet_router.c', 'thermal_heater.c', 'obc_health_mon.c', 'payload_imaging.c', 'fdir_fault_isolate.c']
    is_faulty = [m in fault_modules for m in modules_df['module'].values]
    
    # Plot non-faulty modules
    ax.scatter(cc[~np.array(is_faulty)], cost[~np.array(is_faulty)], 
               c=COLORS['blue'], s=40, alpha=0.7, edgecolors='black', 
               linewidth=0.4, label='Non-faulty', marker='o')
    
    # Plot faulty modules (highlighted)
    ax.scatter(cc[np.array(is_faulty)], cost[np.array(is_faulty)], 
               c=COLORS['red'], s=60, alpha=0.9, edgecolors='black', 
               linewidth=0.6, label='Faulty', marker='s')
    
    # Trend line
    z = np.polyfit(cc, cost, 1)
    p = np.poly1d(z)
    x_trend = np.linspace(cc.min(), cc.max(), 100)
    ax.plot(x_trend, p(x_trend), color=COLORS['gray'], linestyle='--', 
            linewidth=0.8, label='Trend')
    
    # Correlation coefficient annotation
    corr = np.corrcoef(cc, cost)[0, 1]
    ax.text(0.05, 0.95, f'$r$ = {corr:.2f}', transform=ax.transAxes, 
            fontsize=8, verticalalignment='top',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', 
                     edgecolor=COLORS['gray'], alpha=0.9))
    
    ax.set_xlabel('Cyclomatic Complexity')
    ax.set_ylabel('Cost Score')
    
    # Legend outside data area
    ax.legend(loc='lower right', fontsize=7, framealpha=0.9, 
              markerscale=0.8, handletextpad=0.3)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()


def fig5_detection_timeline(samples: Dict, output_path: Path) -> None:
    """Figure 5: Detection timeline comparison for faulty modules."""
    fig, ax = plt.subplots(figsize=set_size(IEEE_COLUMN_WIDTH_PT, aspect_ratio=0.65))
    
    sample = samples.get('sample_03_halstead_only', list(samples.values())[0])
    fault_df = sample['fault_df']
    
    # Get detected faults
    baseline = fault_df[(fault_df['strategy'] == 'baseline') & (fault_df['detected'] == 1)]
    prioritized = fault_df[(fault_df['strategy'] == 'prioritized') & (fault_df['detected'] == 1)]
    
    modules = sorted(baseline['module'].unique())
    
    y = np.arange(len(modules))
    height = 0.35

    time_col = sample.get('time_col', 'ttffd_time_ms')
    baseline_vals = [baseline[baseline['module'] == m][time_col].values[0] for m in modules]
    prioritized_vals = [prioritized[prioritized['module'] == m][time_col].values[0] for m in modules]

    bars1 = ax.barh(y - height/2, baseline_vals, height, label='Baseline',
                    color=COLORS['orange'], edgecolor='black', linewidth=0.4)
    bars2 = ax.barh(y + height/2, prioritized_vals, height, label='Prioritized',
                    color=COLORS['green'], edgecolor='black', linewidth=0.4)

    ax.set_xlabel('TTFFD (ms)')
    ax.set_ylabel('Module')
    ax.set_yticks(y)
    ax.set_yticklabels([m.replace('.c', '') for m in modules])
    ax.invert_yaxis()

    # Add improvement annotations (delta values, in ms)
    max_val = max(max(baseline_vals), max(prioritized_vals))
    for i, (b, p) in enumerate(zip(baseline_vals, prioritized_vals)):
        improvement = b - p
        ax.annotate(f'$\\Delta${improvement:.0f}ms', xy=(max_val * 1.02, i),
                   fontsize=6, va='center', color=COLORS['green'])

    # Legend - position carefully to avoid overlap
    ax.legend(loc='lower right', fontsize=7, framealpha=0.9)

    # Extend x-axis slightly for annotations
    ax.set_xlim(0, max_val * 1.18)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()


def fig6_boxplot_comparison(samples: Dict, output_path: Path) -> None:
    """Figure 6: Box plot of detection indices across all samples."""
    fig, ax = plt.subplots(figsize=set_size(IEEE_COLUMN_WIDTH_PT, aspect_ratio=0.7))
    
    baseline_data = []
    prioritized_data = []
    
    for name in sorted(samples.keys()):
        fault_df = samples[name]['fault_df']
        time_col = samples[name].get('time_col', 'ttffd_time_ms')
        baseline = fault_df[(fault_df['strategy'] == 'baseline') & (fault_df['detected'] == 1)]
        prioritized = fault_df[(fault_df['strategy'] == 'prioritized') & (fault_df['detected'] == 1)]

        baseline_data.extend(baseline[time_col].values)
        prioritized_data.extend(prioritized[time_col].values)
    
    # Create boxplot with proper styling
    bp = ax.boxplot([baseline_data, prioritized_data], 
                    tick_labels=['Baseline', 'Prioritized'],
                    patch_artist=True, widths=0.5,
                    medianprops=dict(color='black', linewidth=1),
                    flierprops=dict(marker='o', markersize=3, alpha=0.5))
    
    # Color boxes
    bp['boxes'][0].set_facecolor(COLORS['orange'])
    bp['boxes'][0].set_alpha(0.7)
    bp['boxes'][1].set_facecolor(COLORS['green'])
    bp['boxes'][1].set_alpha(0.7)
    
    ax.set_ylabel('TTFFD (ms)')

    # Add mean markers
    means = [np.mean(baseline_data), np.mean(prioritized_data)]
    ax.scatter([1, 2], means, marker='D', color=COLORS['red'], s=25, 
               zorder=3, label='Mean', edgecolors='black', linewidth=0.3)
    
    # Statistical annotation - place at top of figure, not overlapping
    improvement = (means[0] - means[1]) / means[0] * 100
    ax.text(0.5, 0.97, f'Mean improvement: {improvement:.1f}%', 
            transform=ax.transAxes, fontsize=7, ha='center', va='top',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', 
                     edgecolor=COLORS['gray'], alpha=0.9))
    
    # Extend y-axis slightly to make room for annotation
    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax * 1.1)
    
    # Legend outside data area
    ax.legend(loc='upper right', fontsize=7, framealpha=0.9)
    
    plt.tight_layout()
    save_figure(fig, output_path.with_suffix(''))
    plt.close()


def main() -> None:
    """Standalone figure generation is deprecated; this is now a styling library.

    This module is retained only for the shared IEEE styling it exports
    (rcParams applied on import, COLORS, set_size, save_figure, and the width
    constants), which scripts/run_experiment_sweep.py imports. The former
    fig1..fig6 generators and load_all_samples read the retired sample_01..09
    layout and no longer match the current experiment, so main() no longer runs
    them (doing so overwrote paper figures with degenerate output). Regenerate
    the paper figures from the sweep instead.
    """
    print("generate_paper_figures.py is a styling-helper module only.")
    print("To (re)generate the paper figures, run:")
    print("    python scripts/run_experiment_sweep.py --figures-only")


if __name__ == "__main__":
    main()

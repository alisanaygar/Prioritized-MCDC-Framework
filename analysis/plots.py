#!/usr/bin/env python3
"""
Generate the two requested comparative figures (APFD and All Configurations)
and save them directly to the specified output directory.
This script replaces the old per-sample plotting logic.
"""

import argparse
from pathlib import Path
import sys
import matplotlib.pyplot as plt
import numpy as np

# Import common logic from generate_paper_figures
sys.path.append(str(Path(__file__).parent.parent))
from analysis.generate_paper_figures import load_all_samples, fig2_apfd_comparison, set_size, IEEE_TEXT_WIDTH_PT, COLORS

def fig_all_configurations_comparison(samples: dict, output_path: Path) -> None:
    """Dynamically generate the All Configurations Comparison using all samples.
    
    Uses wall-clock TTFFD (ms) from benchmarked per-test timing data.
    """
    # Dynamically get all sample names from the loaded samples, sorted by name
    sample_order = sorted(list(samples.keys()))
    num_samples = len(sample_order)
    
    # Adjust figure width dynamically if there are many samples
    width_ratio = max(1.0, num_samples / 9.0)
    fig, ax = plt.subplots(figsize=set_size(IEEE_TEXT_WIDTH_PT * width_ratio, aspect_ratio=0.42 / width_ratio))
    x = np.arange(num_samples)
    width = 0.35
    
    baselines = []
    prioritized = []
    improvements = []
    
    for name in sample_order:
        if name in samples:
            s = samples[name]
            
            # Use wall-clock time (ttffd_time_ms or total_time_ms fallback)
            fault_df = s['fault_df']
            time_col = s.get('time_col', 'ttffd_time_ms')
            if time_col not in fault_df.columns:
                time_col = 'total_time_ms' if 'total_time_ms' in fault_df.columns else 'ttffd_time_ms'
            
            b = fault_df[(fault_df['strategy'] == 'baseline') & (fault_df['detected'] == 1)]
            p = fault_df[(fault_df['strategy'] == 'prioritized') & (fault_df['detected'] == 1)]
            
            b_time = b[time_col].mean() if len(b) > 0 else 0
            p_time = p[time_col].mean() if len(p) > 0 else 0
            
            baselines.append(b_time)
            prioritized.append(p_time)
            
            if b_time > 0:
                imp = ((b_time - p_time) / b_time) * 100
            else:
                imp = 0
            improvements.append(imp)
        else:
            baselines.append(0)
            prioritized.append(0)
            improvements.append(0)
            
    bars1 = ax.bar(x - width/2, baselines, width, label='Baseline', color='#d9d9d9', edgecolor='#666666', linewidth=0.5)
    bars2 = ax.bar(x + width/2, prioritized, width, label='Prioritized', color='#a6bddb', edgecolor='#666666', linewidth=0.5)
    
    for i, (bar, imp) in enumerate(zip(bars2, improvements)):
        if imp != 0 or baselines[i] != 0:
            ypos = bar.get_height() + max(baselines) * 0.02
            color = '#006400' if imp > 0 else '#8B0000'
            sign = '+' if imp > 0 else ''
            ax.text(bar.get_x() + bar.get_width()/2, ypos, f'{sign}{imp:.1f}%', ha='center', va='bottom', fontsize=5, fontweight='bold', color=color)
            
    ax.set_ylabel('TTFFD (ms)')
    ax.set_xlabel('Configuration')
    ax.set_title(f'TTFFD: All {num_samples} Configurations')
    ax.set_xticks(x)
    
    import re
    labels = []
    for n in sample_order:
        match = re.match(r'sample_0*(\d+)(_.*)?', n)
        if match:
            labels.append(f"S{match.group(1)}")
        else:
            labels.append(n)
    
    ax.set_xticklabels(labels, fontsize=7, rotation=45, ha='right')
    ax.legend(loc='lower left', bbox_to_anchor=(1.01, 0.02), fontsize=6, framealpha=0.9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    
    # Save standard PDF
    fig.savefig(output_path.with_suffix('.pdf'), format='pdf', bbox_inches='tight')
    plt.close()


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True, help="Directory to save figures")
    return parser.parse_args()


def main():
    args = parse_args()
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n" + "="*80)
    print("GENERATING DYNAMIC COMPARATIVE FIGURES")
    print(f"Output Directory: {output_dir}")
    print("="*80 + "\n")
    
    print("Loading samples for overall comparison...")
    samples = load_all_samples()
    print(f"Loaded {len(samples)} samples.")
    
    print("\n[1/2] Generating fig_apfd_comparison...")
    fig2_apfd_comparison(samples, output_dir / "fig_apfd_comparison.pdf")
    
    print("\n[2/2] Generating fig_all_configurations_comparison...")
    fig_all_configurations_comparison(samples, output_dir / "fig_all_configurations_comparison.pdf")
    
    print(f"\nFigures successfully generated in {output_dir}!")

if __name__ == '__main__':
    main()
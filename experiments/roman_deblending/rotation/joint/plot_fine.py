"""Make the paired displacement summary from development decisions."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter


SHIFTS = tuple(i / 4 for i in range(8, 17))
METHODS = ('local', 'bilinear')
DIRECTIONS = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')


def aggregate(folder):
    data = defaultdict(dict)
    panels = {'sky': 'recovery', 'mixed': 'recovery',
              'aligned': 'aligned', 'independent': 'independent'}
    with (folder / 'decisions.csv').open(newline='') as stream:
        for r in csv.DictReader(stream):
            panel = panels.get(r['kind'])
            if not panel:
                continue
            key = panel, r['method'], float(r['distance']), r['direction']
            value = int(r['hit' if panel == 'recovery' else 'call'])
            if value not in (0, 1) or r['id'] in data[key]:
                raise ValueError(f'invalid or duplicate result at {key}')
            data[key][r['id']] = value
    result = {}
    for panel in set(panels.values()):
        ids = None
        for method in METHODS:
            curve = []
            for shift in SHIFTS:
                count = 0
                for direction in DIRECTIONS:
                    scene = data[panel, method, shift, direction]
                    if ids is None:
                        ids = set(scene)
                    if len(scene) != 108 or scene.keys() != ids:
                        raise ValueError('incomplete or unpaired direction')
                    count += sum(scene.values())
                mean = count / len(DIRECTIONS)
                curve.append(100 * mean / 108 if panel == 'recovery' else mean)
            result[panel, method] = curve
    return result


def draw(folder):
    curves = aggregate(folder)
    ink, muted, rust = '#142f43', '#465f71', '#a24f1e'
    fig, axes = plt.subplots(3, 1, figsize=(10, 8.4), sharex=True)
    fig.subplots_adjust(left=.095, right=.795, top=.795, bottom=.143, hspace=.56)
    fig.text(.064, .944, 'NVCPP    /    V2.4    /    SYNTHETIC DEVELOPMENT',
             size=10, color='#09675b', weight='bold')
    fig.text(.064, .898, 'Fine detector displacement', size=22, weight='bold', color=ink)
    panels = [('recovery', 'Companions recovered', 78, 'At least 78%'),
              ('aligned', 'Near-aligned false confirmations per 108 controls', 5, 'At most 5'),
              ('independent', 'Unrelated false confirmations per 108 controls', 1, 'At most 1')]
    for ax, (panel, title, threshold, label) in zip(axes, panels):
        ax.set_title(title, loc='left', pad=9, size=12, color=ink, weight='bold')
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#dfe6ea', lw=.85)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=muted, labelsize=10)
        ax.set_xticks(SHIFTS, [f'{d:.2f}' for d in SHIFTS])
        ax.set_xlim(1.96, 4.04)
        ax.axhline(threshold, lw=1.4, color=rust, ls=(0, (4, 3)))
        ax.text(1.024, threshold, label, transform=ax.get_yaxis_transform(),
                size=10, weight='bold', color=rust, va='center')
        ax.plot(SHIFTS, curves[panel, 'local'], '-o', lw=3.2, ms=8, color='#235284',
                label='V2.4-B   Nearest two')
        ax.plot(SHIFTS, curves[panel, 'bilinear'], '--s', lw=1.7, ms=4.8,
                color='#008574', markeredgecolor='white', mew=.9, dashes=(4, 2),
                label='V2.4-C   Bilinear')
        ax.margins(y=.16)
        if panel == 'recovery':
            ax.yaxis.set_major_locator(MaxNLocator(4))
            ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=1))
        else:
            ax.set_ylim(bottom=-ax.get_ylim()[1] * .06)
            ax.yaxis.set_major_locator(MaxNLocator(4, integer=True))
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, loc='center left',
               bbox_to_anchor=(.054, .856), ncol=2, labelcolor=ink, fontsize=11)
    axes[-1].set_xlabel('Detector shift in exposure E (pixels)', color=ink, labelpad=9, size=11)
    fig.text(.062, .040, 'Each point averages eight directions on the same 108 scenes per group. '
             'Overlapping markers indicate similar results.', color=muted, size=9.5)
    fig.savefig(folder / 'transition.png', dpi=165, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    draw(parser.parse_args().folder)

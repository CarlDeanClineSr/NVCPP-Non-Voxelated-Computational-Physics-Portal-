"""Descriptive counts for the 12-field partial-motion pilot. No acceptance tests."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import plan_motion as plan

RULES = ['base', 'L', 'S', 'T', 'LS', 'LT', 'ST', 'LST']
CASE = ['arm', 'shift', 'kind', 'fraction', 'nominal_gap']
PAIR = ['id', 'site', 'regime', 'direction', 'nominal_gap']


def prepare(folder):
    data = pd.read_csv(folder / 'views.csv', keep_default_na=True)
    for field in ('fraction', 'nominal_gap'):
        data[field] = pd.to_numeric(data[field], errors='raise')
    expected = list(plan.rows())
    plan.verify(expected)
    keys = CASE + ['site', 'regime', 'direction']
    counts = data.groupby(keys, dropna=False).size().reset_index(name='count')
    checked = counts.merge(pd.DataFrame(expected)[keys], on=keys, how='outer',
                           indicator=True, validate='one_to_one')
    if (not checked['_merge'].eq('both').all() or not checked['count'].eq(12).all()
            or data.duplicated(keys + ['id']).any() or set(data.id) != set(range(12))
            or set(data.seed) != set(range(150269000, 150269012))
            or not data.groupby('id').seed.nunique().eq(1).all()):
        raise ValueError('Unexpected pilot geometry or field inventory')
    flags = data[RULES + ['D_pass']]
    if not flags.isin([0, 1]).all().all():
        raise ValueError('Incomplete decision bits')
    data[flags.columns] = flags.astype(int)
    if ((data.base > data.D_pass).any() or
            data[RULES[1:]].gt(data.base, axis=0).any().any()):
        raise ValueError('Unexpected new call during confirmation')
    # Event columns report correctly located hits for positives, false calls otherwise.
    bad_position = data.kind.eq('positive') & ~data.error.le(1)
    data['localization_losses'] = data.base * bad_position
    data.loc[bad_position, RULES] = 0
    data['views'] = 1
    return data


def aggregate(data, by):
    keys = by + CASE
    cols = ['views', 'D_pass', 'localization_losses'] + RULES
    return data.groupby(keys, dropna=False, as_index=False)[cols].sum()


def matched(data):
    jitter = data[data.kind.eq('jitter') & data.nominal_gap.isin([1., 1.5, 2.])]
    cols = PAIR + ['fraction'] + RULES
    both = jitter.loc[jitter['shift'].eq(2), cols].merge(
        jitter.loc[jitter['shift'].eq(4), cols], on=PAIR, how='outer',
        suffixes=('_2', '_4'), validate='one_to_one', indicator=True)
    if not both['_merge'].eq('both').all() or len(both) != 3456:
        raise ValueError('Unmatched detector-shift pairs')
    rows = []
    for scope, sub in [('all', both), ('center_regional', both[
            both.site.eq('center') & both.regime.eq('regional')])]:
        for (gap, f2, f4), group in sub.groupby(['nominal_gap', 'fraction_2', 'fraction_4']):
            for rule in RULES:
                a, b = group[rule+'_2'].eq(1), group[rule+'_4'].eq(1)
                rows.append(dict(scope=scope, nominal_gap=gap, fraction_2=f2, fraction_4=f4,
                                 rule=rule, pairs=len(group), calls_2=a.sum(), calls_4=b.sum(),
                                 only_2=(a & ~b).sum(), only_4=(b & ~a).sum(),
                                 both=(a & b).sum(), neither=(~a & ~b).sum()))
    return pd.DataFrame(rows)


def draw(totals, pairs, dest):
    primary = totals[totals.kind.eq('jitter') & totals.arm.eq('primary')].sort_values('fraction')
    track = pairs[pairs.scope.eq('all') & pairs.rule.eq('T')].sort_values('nominal_gap')
    ink, muted, blue, teal, rust = '#102E43', '#486379', '#27558B', '#007769', '#B75025'
    fig = plt.figure(figsize=(12.5, 6.0), facecolor='white')
    fig.text(.053, .932, 'NVCPP    /    V2.5      •      SYNTHETIC ENGINEERING PILOT', fontsize=10,
             weight='bold', color=teal)
    fig.text(.053, .853, 'When an artifact moves with the detector shift', fontsize=22,
             color=ink, weight='bold')
    fig.text(.053, .791, 'Jittered artifacts   •   12 fields × 4 sites × 3 optical regimes × 8 directions'
             ' = 1,152 repeated views per setting', fontsize=11, color=muted)
    left = fig.add_axes([.082, .248, .395, .37])
    right = fig.add_axes([.576, .248, .38, .37])
    left.set_title('False calls at a 4 px shift', loc='left', color=ink, fontsize=13,
                   weight='bold', pad=44)
    right.set_title('Track check at equal nominal gaps', loc='left', color=ink, fontsize=13,
                    weight='bold', pad=44)
    for rule, label, color, style in [('base','V2.4',blue,'o-'), ('T','Track check',teal,'s--'),
                                      ('LST','All three',rust,'^:')]:
        left.plot(primary.fraction * 100, primary[rule], style, color=color, ms=6, lw=2, label=label)
    left.set_xticks(primary.fraction*100, [f'{f*100:g}%' for f in primary.fraction])
    left.set_xlim(-4, 104)
    left.set_xlabel('Fraction of the shift followed by the artifact', color=ink, labelpad=10)
    right.set_xticks(range(3), [f'{g:g} px' for g in track.nominal_gap])
    right.set_xlabel('Distance left before jitter', color=ink, labelpad=10)
    for label, counts, color, dx in [('2 px shift', track.calls_2, blue, -.18),
                                     ('4 px shift', track.calls_4, teal, .18)]:
        bars = right.bar(np.arange(3)+dx, counts, .33, color=color, label=label)
        right.bar_label(bars, color=ink, padding=4, size=10, weight='bold')
    for ax,ncol in [(left,3),(right,2)]:
        ax.set_ylim(-12, 1280)
        ax.set_yticks([0,288,576,864,1152], ['0','288','576','864','1,152'])
        ax.tick_params(length=0, pad=7, colors=muted, labelsize=9)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#DBE6EB')
        ax.legend(loc='lower left', ncol=ncol, bbox_to_anchor=(0,1.018), labelcolor=ink,
                  fontsize=10, handlelength=2, frameon=False, borderaxespad=0)
        ax.set_ylabel('False calls', color=muted, size=9)
    fig.text(.053, .084, 'At a 1 px gap, the artifact follows 50% of a 2 px shift or 75% of a 4 px shift.'
             ' Each pair shares its initial fit.', size=10, color=ink)
    fig.text(.053, .039, 'The same 12 fields appear throughout. These counts describe the pilot only.',
             size=9.5, color=muted)
    fig.savefig(dest / 'motion_pilot.png', dpi=160, facecolor='white')
    plt.close(fig)


def summarize(source, dest):
    data = prepare(source)
    totals = aggregate(data, [])
    pairs = matched(data)
    dest.mkdir(exist_ok=True)
    for name, df in [('totals', totals), ('site_regime', aggregate(data, ['site','regime'])),
                     ('directions', aggregate(data, ['direction'])), ('matched_gap', pairs)]:
        df.to_csv(dest / (name + '.csv'), index=False, lineterminator='\n')
    draw(totals, pairs, dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    options = parser.parse_args()
    summarize(options.source, options.dest)

"""Paired field bootstrap for the frozen, full V2.5 development schedule."""
import argparse
import csv
from itertools import product
import math
import os
from pathlib import Path

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
import plan_motion as plan

SEED, DRAWS, N = 150265000, 10_000, 108
RULES = ('base', 'L', 'S', 'T', 'LS', 'LT', 'ST', 'LST')
KEYS = ('arm', 'shift', 'kind', 'fraction', 'nominal_gap')
CELLS = list(product(plan.SITES, plan.REGIMES))


def read(folder):
    """Stream into a paired array indexed by scene, detector cell, field, direction, rule."""
    rows = list(plan.rows())
    plan.verify(rows)
    scenes = list(dict.fromkeys(tuple(b[k] for k in KEYS) for b in rows))
    shape = (len(scenes), len(CELLS), N, len(plan.DIRECTIONS), len(RULES))
    events = np.full(shape, -1, dtype=np.int8)
    coordinates = []
    labels = ('arm', 'site', 'regime', 'direction', 'kind', 'shift', 'fraction', 'nominal_gap')
    for b in rows:
        scene = scenes.index(tuple(b[k] for k in KEYS))
        cell = CELLS.index((b['site'], b['regime']))
        direction = plan.DIRECTIONS.index(b['direction'])
        label = tuple('' if b[k] is None else str(b[k]) for k in labels)
        coordinates.append((scene, cell, direction, b['first_seed'], label))

    with (folder/'views.csv').open(newline='') as stream:
        reader = csv.reader(stream)
        header = next(reader)
        block, ident, seed, error = map(header.index, ('block', 'id', 'seed', 'error'))
        positions = list(map(header.index, labels))
        flags = list(map(header.index, RULES))
        for r in reader:
            index, i, s = int(r[block]), int(r[ident]), int(r[seed])
            if not 0 <= index < len(rows) or plan.START+i != s:
                raise ValueError('Unexpected schedule block or seed')
            scene, cell, dr, first, label = coordinates[index]
            if not 0 <= s-first < N or tuple(r[j] for j in positions) != label:
                raise ValueError('Incorrect field or motion metadata')
            item = events[scene, cell, s-first, dr]
            values = [int(r[j]) for j in flags]
            if item[0] != -1 or min(values) < 0 or max(values) > values[0] or values[0] > 1:
                raise ValueError('Duplicate view, non-binary decision, or new call')
            if not math.isfinite(float(r[error])):
                raise ValueError('Invalid localization error')
            item[:] = 0 if i < N and float(r[error]) > 1 else values
    if events.size != 3_400_704 or (events < 0).any():
        raise ValueError('Incomplete full development schedule')
    return scenes, events


def bootstrap_weights():
    """One count matrix for positives, another for controls. Reuse across all views."""
    rng = np.random.default_rng(SEED)
    return tuple(rng.multinomial(N, np.full(N, 1/N), size=DRAWS).astype(float) for _ in range(2))


def bounds(weights, values):
    """Resample field means, never individual views. Last axis is the field."""
    shape = values.shape[:-1]
    flat = values.reshape(-1, N)
    result = np.empty((len(flat), 2))
    for start in range(0, len(flat), 64):
        block = flat[start:start+64]
        sims = block @ weights.T / N
        result[start:start+len(block)] = np.percentile(
            sims, [2.5, 97.5], axis=1, overwrite_input=True).T
    return result.reshape(*shape, 2)


def compare(scenes, events, weights):
    """Include all abstentions in the denominator. No pooling for formal gates."""
    positive, control = weights
    rates, pairs = [], []
    jitter = {(d, f): i for i, (_, d, k, f, _) in enumerate(scenes) if k == 'jitter'}
    is_pos = np.array([s[2] == 'positive' for s in scenes])
    for site, regime in product([*plan.SITES, 'all'], [*plan.REGIMES, 'all']):
        ix = [j for j, (s,r) in enumerate(CELLS)
              if site in (s, 'all') and regime in (r, 'all')]
        # Input shape is scene, site/regime, field, direction, rule.
        subset = events[:,ix]
        nviews = N * len(ix) * len(plan.DIRECTIONS)
        totals = subset.sum(axis=(1,3)).transpose(0,2,1)
        count = totals.sum(axis=-1)
        by_id = totals * (100.0*N/nviews)
        contrast = by_id - by_id[:,0:1]
        bands = np.empty((2, len(scenes), len(RULES), 2))
        for mask, draw in ((is_pos,positive),(~is_pos,control)):
            bands[:,mask] = bounds(draw, np.stack([by_id[mask],contrast[mask]]))
        for j, scene in enumerate(scenes):
            for k, rule in enumerate(RULES):
                lo, hi = bands[0,j,k]
                rates.append(dict(site=site, regime=regime, **dict(zip(KEYS, scene)), rule=rule,
                    event='recovery' if is_pos[j] else 'false_call', fields=N, views=nviews,
                    count=count[j,k], affected_fields=np.count_nonzero(totals[j,k]),
                    pct=by_id[j,k].mean(), lo_pct=lo, hi_pct=hi,
                    per108=count[j,k]*N/nviews, lo_per108=lo*N/100, hi_per108=hi*N/100,
                    vs_base_pp=contrast[j,k].mean(), lo_vs_base_pp=bands[1,j,k,0],
                    hi_vs_base_pp=bands[1,j,k,1]))
        for match, frac2 in product(('gap','fraction'), (0.,.25,.5)):
            frac4 = (1+frac2)/2 if match == 'gap' else frac2
            i2,i4 = jitter[2,frac2],jitter[4,frac4]
            both = (subset[i2] & subset[i4]).sum(axis=(0,1,2))
            delta = by_id[i4]-by_id[i2]
            extra = delta-delta[:1]
            ci, ci_extra = bounds(control, np.stack([delta,extra]))
            for k, rule in enumerate(RULES):
                a,b,c = count[i2,k],count[i4,k],both[k]
                pairs.append(dict(site=site, regime=regime, match=match,
                    fraction_2=frac2, fraction_4=frac4, gap_2=2*(1-frac2), gap_4=4*(1-frac4),
                    rule=rule, fields=N, pairs=nviews, calls_2=a, calls_4=b,
                    both=c, only_2=a-c, only_4=b-c, neither=nviews-a-b+c,
                    delta_pp=delta[k].mean(), lo_pp=ci[k,0], hi_pp=ci[k,1],
                    extra_pp=extra[k].mean(), lo_extra_pp=ci_extra[k,0],
                    hi_extra_pp=ci_extra[k,1]))
    return rates, pairs


def table(path, rows):
    with path.open('w', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(float(v), 8) if isinstance(v, np.floating) else v
                        for k,v in r.items()})


def note(path, rates, pairs):
    def primary(row):
        return row['site']=='center' and row['regime']=='regional'

    def interval(r, point, low, high):
        return f"{r[point]:.2f} [{r[low]:.2f}, {r[high]:.2f}]"

    def pct(r):
        return interval(r, 'pct', 'lo_pct', 'hi_pct')

    lines = ['# V2.5 field-level uncertainty', '',
             'Center site, regional optics. The primary challenge uses jittered artifacts '
             'and a 4 px shift. Rates are percentages. Differences are percentage points. '
             'Brackets give pointwise 95% percentile intervals.', '',
             '| Event | V2.4 rate | Track rate | Track minus V2.4 |',
             '|---|---:|---:|---:|']
    base = {(r['kind'],r['fraction']):r for r in rates if
            primary(r) and r['rule']=='base' and r['shift']==4}
    for r in rates:
        kind, fraction = r['kind'], r['fraction']
        if not primary(r) or r['rule']!='T' or r['shift']!=4:
            continue
        if kind not in ('positive','independent','persistent','jitter'):
            continue
        event = (f'Jittered false calls at {100*fraction:g}%' if kind=='jitter' else
                 {'positive':'Recovery','independent':'Unrelated false calls',
                  'persistent':'Persistent false calls'}[kind])
        diff = interval(r,'vs_base_pp','lo_vs_base_pp','hi_vs_base_pp')
        lines.append(f'| {event} | {pct(base[kind,fraction])} | {pct(r)} | {diff} |')
    lines += ['', '## Moving from 2 px to 4 px', '',
              'Each row compares 864 paired jittered-control views. A positive change means '
              'more false calls at 4 px. The final column subtracts the baseline change from '
              'the track change, pairing both shifts and both rules within each field.', '',
              '| Held equal | Followed at 2 / 4 px | Track calls at 2 / 4 px | '
              'V2.4 change | Track change | Difference of changes |',
              '|---|---|---|---:|---:|---:|']
    ref = {(r['match'],r['fraction_2']):r for r in pairs if primary(r) and r['rule']=='base'}
    for r in pairs:
        if not primary(r) or r['rule']!='T':
            continue
        b=ref[r['match'],r['fraction_2']]
        label = f"{r['gap_2']:g} px gap" if r['match']=='gap' else "Fraction"
        f = f"{100*r['fraction_2']:g}% / {100*r['fraction_4']:g}%"
        lines.append(f"| {label} | {f} | {r['calls_2']} / {r['calls_4']} | "
                     f"{interval(b,'delta_pp','lo_pp','hi_pp')} | "
                     f"{interval(r,'delta_pp','lo_pp','hi_pp')} | "
                     f"{interval(r,'extra_pp','lo_extra_pp','hi_extra_pp')} |")
    lines += ['', '## Interpretation and files', '',
        '- [rates.csv](rates.csv) reports all sites, regimes, challenges and rules. '
        'Positive events require localization within one pixel. Control events are false '
        'confirmations. An abstention stays in the denominator and contributes no event. '
        'A low event rate for controls alone does not prove successful rejection. '
        'Rows labeled all are descriptive equal-weight averages across the named dimension.',
        '- [pairs.csv](pairs.csv) reports jittered controls with equal nominal gap or equal '
        'followed fraction. Delta is 4 minus 2 px. Extra is delta minus the baseline delta. '
        'At equal gap, the fraction changes. At equal fraction, the gap changes. '
        'E optics, detector coordinates and noise can also vary with shift. These paired '
        'contrasts test invariance in this simulation and cannot uniquely isolate a physical cause.',
        '- The bootstrap uses 10,000 multinomial resamples of 108 entire field IDs with replacement '
        'from seed 150265000, positives first and controls second. A draw keeps every direction, '
        'site, regime, fraction, family and method for the same field together. Contrasts use '
        'the same draw on both sides. The intervals describe sensitivity to the empirical mix '
        'of synthetic geometries. They are unadjusted for multiple comparisons. With no observed '
        'events, an interval of [0, 0] reflects the empirical support only. It cannot bound unseen risk.',
        '- Only the original 120-evaluation run is summarized here. The 2 px diagnostic arm has '
        'no genuine companions. No acceptance criterion uses the intervals or pooled rates.', '']
    path.write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    scenes,events=read(args.source)
    rates,pairs=compare(scenes,events,bootstrap_weights())
    args.destination.mkdir(exist_ok=True)
    table(args.destination/'rates.csv',rates)
    table(args.destination/'pairs.csv',pairs)
    note(args.destination/'PRIMARY.md',rates,pairs)
    print(len(rates),'rate rows and',len(pairs),'matched contrasts')


if __name__=='__main__':
    main()

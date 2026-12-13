"""Summarize paired disposable runs without loading either fitter or any images."""
import argparse
import csv
from math import isfinite
from pathlib import Path

POSITIVE = ('sky', 'mixed')
CONTROL = ('single', 'fixed', 'blank', 'transient_A', 'transient_B', 'transient_C', 'vanished')
MODES = ('free', 'exact', 'wide', 'narrow')
FACTORS = ('ratio', 'gap', 'angle', 'noise', 'flux', 'beta')
FLAGS = ('v1_pre', 'v2_pre', 'v1_call', 'v2_call', 'v1_hit', 'v2_hit')


def read_rows(path):
    """Keep the repeated optical fits paired and separate from the primary grid."""
    data = {mode: {} for mode in MODES}
    with path.open(newline='', encoding='utf-8') as stream:
        for r in csv.DictReader(stream):
            mode, key = r['mode'], r['id']
            if not key or mode not in data or key in data[mode]:
                raise ValueError(f'Duplicate or invalid field {mode}/{key}')
            if r['group'] not in POSITIVE + CONTROL or r['artifact'] not in ('yes', 'no', 'uncertain'):
                raise ValueError(f'Invalid label in {mode}/{key}')
            for name in FLAGS:
                if r[name] not in ('0', '1'):
                    raise ValueError(f'Invalid {name} in {mode}/{key}')
                r[name] = int(r[name])
            if r['v1_call'] > r['v1_pre'] or r['v1_pre'] > r['v2_pre']:
                raise ValueError(f'Unexpected proposal regression in {mode}/{key}')
            if r['group'] in POSITIVE and any(r[v+'_hit'] > r[v+'_call'] for v in ('v1', 'v2')):
                raise ValueError(f'Unconfirmed hit in {mode}/{key}')
            if r['v2_pre']:
                for name in ('c_single', 'c_fixed'):
                    r[name] = float(r[name])
                    if not isfinite(r[name]):
                        raise ValueError(f'Nonfinite gain in {mode}/{key}')
                passed = min(r['c_single'], r['c_fixed']) > 10
            else:
                passed = False
            if passed != r['v2_call']:
                raise ValueError(f'Inconsistent dual comparison in {mode}/{key}')
            data[mode][key] = r
    primary = data['free']
    ids = data['exact'].keys()
    if not ids or ids != data['wide'].keys() or ids != data['narrow'].keys() or not ids <= primary.keys():
        raise ValueError('Incomplete optical replay pairing')
    if {r['group'] for r in primary.values()} != set(POSITIVE + CONTROL):
        raise ValueError('Incomplete set of field types')
    for mode in MODES[1:]:
        for key, r in data[mode].items():
            if any(r[f] != primary[key][f] for f in ('group', *FACTORS)):
                raise ValueError(f'Unpaired metadata in {mode}/{key}')
    return data


def total(rows, flag):
    return sum(r[flag] for r in rows)


def paired(rows, outcome):
    """Count each field once in each of the two-by-two tables."""
    one, two = 'v1_' + outcome, 'v2_' + outcome
    a, b = total(rows, one), total(rows, two)
    both = sum(r[one] and r[two] for r in rows)
    return [len(rows), a, b, both, b - both, a - both, len(rows) - a - b + both]


def report(data):
    main = list(data['free'].values())
    pos = [r for r in main if r['group'] in POSITIVE]
    neg = [r for r in main if r['group'] in CONTROL]
    n, a, b, *_ = paired(pos, 'hit')
    lines = [
        '# Joint fitting on fresh synthetic fields', '',
        f'V1 recovered **{a}/{n}** companions and V2 recovered **{b}/{n}** '
        f'({100*(b-a)/n:+.1f} percentage points). V1 made **{total(neg, "v1_call")}/{len(neg)}** '
        f'false calls and V2 made **{total(neg, "v2_call")}/{len(neg)}**. '
        'The primary comparison uses one free optical fit per field.',
    ]

    def table(title, headings, rows):
        lines.extend(['', '## ' + title, '', '| ' + ' | '.join(headings) + ' |',
                      '|---' + '|---:' * (len(headings)-1) + '|'])
        for row in rows:
            lines.append('| ' + ' | '.join(map(str, row)) + ' |')

    for groups, sample, metric, title in (
        (POSITIVE, pos, 'hit', 'Confirmed companions within one pixel'),
        (CONTROL, neg, 'call', 'False companions on controls'),
    ):
        rows = [[g, *paired([r for r in sample if r['group'] == g], metric)] for g in groups]
        rows.append(['Total', *paired(sample, metric)])
        table(title, ['Truth', 'Fields', 'V1', 'V2', 'Both', 'V2 only', 'V1 only', 'Neither'], rows)
        if metric == 'hit':
            lines.extend(['', 'Misses include abstentions and confirmed calls outside one pixel. '
                          f'V1 had {total(pos,"v1_call")-a} such off-target calls and '
                          f'V2 had {total(pos,"v2_call")-b}.'])
    lines.extend(['', 'Any confirmed companion on these controls counts as false. '
                  'The vanished group challenges whether a source seen in A and B persists in C.'])
    for name, sample, yes, no in (
        ('V1 recoveries lost by V2', pos, 'v1_hit', 'v2_hit'),
        ('New V2 false calls', neg, 'v2_call', 'v1_call'),
    ):
        keys = [r['id'] for r in sample if r[yes] and not r[no]]
        lines.extend(['', f'**{name}** — ' + (', '.join(keys) if keys else 'none') + '.'])

    vetoes = []
    for label, sample in (('Injected', pos), ('Controls', neg)):
        props = [r for r in sample if r['v2_pre']]
        veto = sum(r['c_single'] <= 10 and r['c_fixed'] > 10 for r in props)
        fixed = sum(r['c_fixed'] <= 10 and r['c_single'] > 10 for r in props)
        rejected = len(props) - total(sample, 'v2_call')
        vetoes.append([label, total(sample, 'v1_pre'), total(sample, 'v1_pre') - total(sample, 'v1_call'),
                       len(props), veto, fixed, rejected - veto - fixed, total(sample, 'v2_call')])
    table('How exposure C changed the proposals',
          ['Truth', 'V1 proposed', 'V1 vetoed', 'V2 proposed', 'Single failed only',
           'Fixed failed only', 'Both failed', 'V2 passed'], vetoes)
    lines.extend(['', 'The last four columns partition the V2 proposals. Each gain must exceed 10. '
                  'Both comparisons use the same C pixels and are statistically dependent.'])
    table('A+B evidence for a persistent fixed artifact', ['Truth', 'Yes', 'No', 'Uncertain'],
          [[g, *[sum(r['group'] == g and r['artifact'] == state for r in main)
                 for state in ('yes', 'no', 'uncertain')]] for g in POSITIVE + ('fixed', 'single')])
    lines.extend(['', 'These A+B labels describe the four steady, nonblank source types. '
                  'An uncertain artifact label can coexist with a confirmed companion.'])

    grid = []
    for factor in FACTORS:
        for value in sorted({r[factor] for r in pos}, key=float):
            sub = [r for r in pos if r[factor] == value]
            count, one, two, _, won, lost, _ = paired(sub, 'hit')
            grid.append([factor, value, count, one, two, won, lost])
    table('Recovery by injected conditions',
          ['Factor', 'Level', 'Fields', 'V1 hits', 'V2 hits', 'Gained', 'Lost'], grid)
    lines.extend(['', 'These are marginal counts. Each field contributes to several rows.'])

    width = []
    for mode in MODES:
        matched = [data[mode][key] for key in data['exact']]
        p = [r for r in matched if r['group'] in POSITIVE]
        q = [r for r in matched if r['group'] in CONTROL]
        width.append([mode, len(p), total(p, 'v1_hit'), total(p, 'v2_hit'),
                      len(q), total(q, 'v1_call'), total(q, 'v2_call')])
    table('Optical width sensitivity on matched fields',
          ['Mode', 'Injected', 'V1 hits', 'V2 hits', 'Controls', 'V1 false', 'V2 false'], width)
    lines.extend(['', 'All four rows reuse the same subset. Exact refers to injected width and ellipse. '
                  'The fitted wing profile may still differ. These replays add no independent fields.',
                  '', '## Scope', '',
                  'The counts describe this synthetic grid. Sparse errors cannot certify a false-positive rate. '
                  'Any subsequent tuning needs fresh checks. This comparison cannot establish flight sensitivity '
                  'or performance on the reserved study.', ''])
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder
    results = read_rows(folder / 'summary.csv')
    (folder / 'REPORT.md').write_text(report(results), encoding='utf-8')

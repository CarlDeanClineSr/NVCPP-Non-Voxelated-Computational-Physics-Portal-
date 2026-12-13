"""Independent V2.6.1 decision-table audit for two regression IDs and 24 fresh IDs.

Rebuild all eight parent rules directly from saved V2.6 gains, then impose
both fixed assignments and the recorded V2.6.1 centroid gate. The centroid
measurement and model fits themselves are outside this table-level check.
Print a machine-readable report to stdout. Keep primary and retry rows separate.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import product
import json
import math
from pathlib import Path

RULES = ('base', 'L', 'S', 'T', 'LS', 'LT', 'ST', 'LST')
ARMS = ('V25', 'A', 'B', 'C')
DIRECTIONS = ('E', 'NE', 'N', 'NW', 'W', 'SW', 'S', 'SE')
FRACTIONS = (0., .25, .375, .5, .625, .75, 1.)
HISTORICAL = '157bb80fd0dceffcf19bd198c052f12bc6bed2d9b8b9326f5228b55258290c08'
SCHEDULE = '36318bb6de9c8476b6415d1f4f7c1857ee940bf5a75920570f0251317e0bd82c'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def records(path):
    with path.open(newline='') as source:
        reader = csv.DictReader(source)
        require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames),
                f'bad headers in {path}')
        for row in reader:
            require(None not in row and None not in row.values(), f'incomplete row in {path}')
            yield row


def bit(row, key):
    require(row[key] in ('0', '1'), f'invalid bit {key}={row[key]}')
    return int(row[key])


def key(row, cohort):
    return (cohort, int(row['id']), int(row['limit']), row['arm'],
            row['direction'], float(row['fraction']))


def parent_rules(row):
    status = row['status']
    require(status in ('yes', 'no', 'uncertain'), 'unknown parent status')
    if status != 'yes':
        return dict.fromkeys(RULES, 0)
    scores = {k: float(row[k]) for k in ('D_single', 'D_fixed', 'E_single', 'E_fixed',
                                         'swapped', 'local', 'track')}
    require(all(map(math.isfinite, scores.values())), 'nonfinite proposal score')
    base = all(scores[k] > 10 for k in ('D_single', 'D_fixed', 'E_single', 'E_fixed'))
    tests = dict(L=scores['local'] > 0, S=scores['swapped'] > 10, T=scores['track'] > 10)
    return {r: int(base and (r == 'base' or all(tests[c] for c in r))) for r in RULES}


def expected(root, cohort, plan):
    historical = cohort == 'regression'
    if historical:
        require(digest(root/'SHA256SUMS') == HISTORICAL, 'wrong regression run')
    seals = {name: token for token, name in
             (line.split() for line in (root/'SHA256SUMS').read_text().splitlines())}
    require(digest(root/'scores.csv') == seals['scores.csv'], 'changed parent scores')
    ids = (0, 15) if historical else range(24)
    wanted = set()
    for i in ids:
        fractions = FRACTIONS if plan[i]['kind'] not in ('positive','independent','persistent') else (0.,)
        wanted.update((cohort, i, 120, arm, dr, f)
                      for arm, dr, f in product(ARMS, DIRECTIONS, fractions))
    result = {}
    for row in records(root/'scores.csv'):
        if historical and int(row['id']) not in ids:
            continue
        k = key(row, cohort)
        _, i, limit, _, _, _ = k
        require(i in ids and k not in result, f'duplicate or invalid parent {k}')
        block = plan[i]
        require(row['kind'] == block['kind'] and int(row['seed']) ==
                (150279000 if historical else 150281000)+i, f'wrong parent seed or kind {k}')
        require(row['pixels'] == seals[f'{i:02}.pixels'] and row['seal'] ==
                seals[f'{i:02}_{limit}.fit'], f'wrong parent seals {k}')
        if limit == 120 and bit(row, 'eligible'):
            wanted.add((cohort, i, 480, *k[3:]))
        result[k] = row
    require(set(result) == wanted, f'incomplete or unscheduled parent rows in {cohort}')
    return result


def audit(fresh, regression, folder):
    path = Path(__file__).with_name('pilot_v261.csv')
    require(digest(path) == SCHEDULE, 'pilot schedule changed')
    plan = {int(row['id']):row for row in records(path)}
    parent = expected(fresh, 'fresh', plan)
    parent.update(expected(regression, 'regression', plan))
    counts = defaultdict(Counter)
    seen = set()
    for row in records(folder/'decisions.csv'):
        k = key(row, row['cohort'])
        cohort, i, limit, arm, dr, f = k
        require(k in parent and k not in seen, f'unknown or duplicate row {k}')
        seen.add(k)
        src = parent[k]
        require(bit(row, 'eligible') == bit(src, 'eligible'), f'wrong replay flag {k}')
        error = float(src['error'])
        require(math.isfinite(error) and math.isclose(float(row['error']), error,
                rel_tol=1e-10, abs_tol=1e-10), f'wrong localization error {k}')
        old = parent_rules(src)
        gate = bit(row, 'centroid_ok')
        for rule in RULES:
            require(bit(src, rule) == bit(row, 'old_'+rule) == old[rule], f'parent {rule} {k}')
            stable = old[rule] * old['S'] * gate
            require(bit(row,'stable_'+rule) == stable, f'stabilized {rule} {k}')
        pos = src['kind'] == 'positive'
        c = counts[(cohort, limit, arm)]
        c['views'] += 1
        c['proposed'] += int(src['status'] == 'yes')
        c['positive' if pos else 'control'] += 1
        c['track_removed_by_assignment'] += old['T'] - old['ST']
        c['track_removed_by_centroid'] += old['ST'] * (1 - gate)
        for mode in ('old', 'stable'):
            call = bit(row, mode+'_T')
            c[mode+'_T_recovered'] += int(call and pos and error <= 1)
            c[mode+'_T_mislocalized'] += int(call and pos and error > 1)
            c[mode+'_T_false'] += int(call and not pos)
    require(seen == set(parent), f'{len(parent)-len(seen)} unaccounted rows')
    return dict(rows=len(seen), rule_pairs=len(seen)*len(RULES), missing=0,
                by_cohort=[dict(cohort=c,limit=l,arm=a,**values)
                           for (c,l,a),values in sorted(counts.items())])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('fresh','regression','folder'):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))

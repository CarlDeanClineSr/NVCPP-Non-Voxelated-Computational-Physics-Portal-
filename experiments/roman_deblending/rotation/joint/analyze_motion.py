"""Tabulate the frozen V2.5 full development grid. Never use pilot or validation fields."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import plan_motion as plan

RULES = ('base', 'L', 'S', 'T', 'LS', 'LT', 'ST', 'LST')
SCORES = ('D_single', 'D_fixed', 'E_single', 'E_fixed', 'local', 'swapped', 'track')
FLAGS = ('fit_failed', 'failed_ab', 'failed_abc', 'exhausted_ab', 'exhausted_abc')
STATUS = ('sky_status', 'sky_reason', *FLAGS)
KEYS = ['site', 'regime', 'arm', 'kind', 'shift', 'fraction']
FIT_KEYS = ['id', 'site', 'regime', 'sha', 'kind']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def primary_status(root, data):
    """Recover original status directly from each sealed, retained fit."""
    from joint_v2 import decide

    records = []
    for i, site, regime, sha in data[FIT_KEYS[:-1]].drop_duplicates().itertuples(index=False):
        raw = (root / f'{i:03}_{regime}_{site}.fit').read_bytes()
        require(hashlib.sha256(raw).hexdigest() == sha, 'fit digest mismatch')
        record = json.loads(gzip.decompress(raw))
        for kind, case in record['cases'].items():
            a = record['starts'][case['start']]['fits'].values()
            b = case['fit']['fits'].values()
            bad_a = any(not m['ok'] for m in a)
            bad_b = any(not m['ok'] for m in b)
            sky = decide(case['fit'], record['meta']['angle'])
            records.append([i, site, regime, sha, kind, sky['sky']['status'], sky['reason'],
                            bad_a or bad_b, bad_a, bad_b, any(m['steps'] >= 120 for m in a),
                            any(m['calls'] >= 120 for m in b)])
    status = pd.DataFrame(records, columns=[*FIT_KEYS, *STATUS])
    return data[FIT_KEYS].merge(status, on=FIT_KEYS, how='left', sort=False,
                                validate='many_to_one')[list(STATUS)]


def read(root):
    file = root / 'views.csv'
    cols = set(pd.read_csv(file, nrows=0))
    secondary = bool(set(STATUS) & cols)
    types = dict.fromkeys(['site', 'regime', 'arm', 'kind', 'direction', 'sha'], 'category')
    types.update(dict.fromkeys([*RULES, 'proposed', 'D_pass', 'shift', 'gap', 'ratio', 'noise'], 'int8'))
    types.update(id='int16', block='int16', seed='int32', fraction='float64', error='float64',
                 normalized_gap='float64', fwhm='float64')
    types.update(dict.fromkeys(SCORES, 'float64'))
    if secondary:
        types.update(sky_status='category', sky_reason='category', **dict.fromkeys(FLAGS, 'int8'))
    d = pd.read_csv(file, usecols=list(types), dtype=types, float_precision='round_trip')
    blocks = list(plan.rows())
    plan.verify(blocks)
    meta = pd.DataFrame(blocks)
    require(len(d) == 425088 and d.block.between(0, len(meta)-1).all(), 'invalid schedule size')
    d.sort_values(['block', 'id'], inplace=True, ignore_index=True)
    # Rows per block must match the complete sequence of scheduled IDs, not just its length.
    ids = (meta.first_seed.to_numpy()[:, None] - plan.START + np.arange(108)).ravel()
    require(np.array_equal(d.block, np.repeat(meta.index, 108)) and
            np.array_equal(d.id, ids) and np.array_equal(d.seed, plan.START + ids), 'wrong ID or seed')
    for k in [*KEYS, 'direction']:
        expected = np.repeat(meta[k].to_numpy(), 108)
        require(np.array_equal(d[k], expected, equal_nan=(k == 'fraction')), f'wrong {k}')
    if not secondary:
        d[list(STATUS)] = primary_status(root, d)
    require(d[list(STATUS)].notna().all().all() and d.sky_status.isin(['yes','no','uncertain']).all(),
            'missing fit status')
    require(d[[*RULES, *FLAGS, 'proposed', 'D_pass']].isin([0, 1]).all().all(), 'nonbinary decision')
    require(np.array_equal(d.fit_failed, d.failed_ab | d.failed_abc), 'inconsistent failure flag')
    require(np.array_equal(d.proposed, d.sky_status == 'yes'), 'inconsistent proposal status')
    require((d.D_pass <= d.proposed).all() and (d.base <= d.D_pass).all() and
            all((d[k] <= d.base).all() for k in RULES), 'invalid safeguard nesting')
    require(np.isfinite(d[['gap','ratio','noise','fwhm','normalized_gap','error']]).all().all(),
            'missing localization or optical measurement')
    return d, meta[[*KEYS, 'direction']], secondary


def stages(d):
    prop = d.proposed.to_numpy(bool)
    failed = d.fit_failed.to_numpy(bool)
    missing = prop & ~np.isfinite(d[list(SCORES)].to_numpy()).all(axis=1)
    valid = ~failed & ~missing
    survivors = valid & d.D_pass.to_numpy(bool)
    common = dict(fit_failed=failed, no_proposal=~prop,
                  uncertain=~failed & (d.sky_status == 'uncertain').to_numpy(),
                  explicit_no=~failed & (d.sky_status == 'no').to_numpy(),
                  missing_score=missing, failed_proposed=failed & prop,
                  D_rejected=valid & prop & ~survivors, D_survivors=survivors,
                  E_gain_rejected=survivors & ~d.base.to_numpy(bool))
    return common, valid


def summary(d, meta):
    """Reduce 108-ID blocks once per rule. Align IDs across all eight directions."""
    common, valid = stages(d)
    pos = (d.kind == 'positive').to_numpy()
    located = ~pos | (d.error.to_numpy() <= 1)
    base = d.base.to_numpy(bool)
    # Match blocks by all design variables except direction.
    groups = meta.groupby(KEYS, sort=False, dropna=False).ngroup().to_numpy()
    grid = np.argsort(groups, kind='stable').reshape(-1, 8)
    require(np.array_equal(groups[grid], np.repeat(np.arange(len(grid))[:,None], 8, axis=1)),
            'incomplete direction set')
    require((meta.direction.to_numpy()[grid] == np.array(plan.DIRECTIONS)).all(), 'direction order')
    cells = meta.iloc[grid[:, 0]].drop(columns='direction').reset_index(drop=True)
    ids = d.id.to_numpy().reshape(-1,108)[grid[:,0]]
    direction, fractions, affected = [], [], []
    sub = pd.DataFrame(dict(id=d.id, cell=groups[d.block], **common))
    for rule in RULES:
        calls = d[rule].to_numpy(bool)
        events = calls & located
        sub[rule] = events
        veto = valid & base & ~calls
        rows = dict(**common, veto=veto, E_rejected=common['E_gain_rejected'] | veto,
                    valid_calls=valid & calls, flagged_calls=~valid & calls, calls=calls,
                    location_miss=calls & ~located, events=events,
                    gains=events & ~base, losses=base & located & ~events)
        terminal = [failed := rows['fit_failed'], rows['missing_score'] & ~failed,
                    rows['uncertain'], rows['explicit_no'], rows['D_rejected'],
                    rows['E_rejected'], rows['valid_calls']]
        require((sum(a.astype('int8') for a in terminal) == 1).all(), 'incomplete decision accounting')
        bydir, both = meta.copy(), cells.copy()
        lists = cells.copy()
        lists['rule'] = bydir['rule'] = both['rule'] = rule
        bydir['n'], both['n'] = 108, 864
        for key, mask in rows.items():
            counts = mask.reshape(-1, 108).sum(axis=1)
            bydir[key] = counts
            both[key] = counts[grid].sum(axis=1)
        for key, mask in [('event_ids', events), ('changed_ids', rows['gains'] | rows['losses']),
                          ('failed_ids', common['fit_failed']), ('uncertain_ids', common['uncertain'])]:
            bydir[key] = mask.reshape(-1,108).sum(axis=1)
            seen = mask.reshape(-1,108)[grid].any(axis=1)
            both[key] = seen.sum(axis=1)
            lists[key] = [' '.join(map(str, a[b])) for a,b in zip(ids,seen)]
        for table in (bydir, both):
            table['E_reject_rate'] = table.E_rejected / table.D_survivors.replace(0, np.nan)
            table['per108'] = table.events * 108 / table.n
        direction.append(bydir)
        fractions.append(both)
        affected.append(lists)
    return pd.concat(direction, ignore_index=True), pd.concat(fractions, ignore_index=True), \
        pd.concat(affected, ignore_index=True), sub, cells


def gates(direction, fractions):
    refkeys = ['site', 'regime', 'rule']
    paired = [*refkeys, 'direction']
    prim = direction[direction.arm == 'primary']
    refs = pd.DataFrame({
        name: prim[(prim.kind == k) & (prim.fraction.isna() | (prim.fraction == 0))]
            .set_index(paired).events
        for k, name in [('positive','hits'),('independent','independent'),
                        ('persistent','persistent'),('jitter','jitter0')]
    }).reset_index()
    require(len(refs) == 768 and refs.notna().all().all(), 'incomplete references')
    refs['references_pass'] = ((refs.hits >= 85) & (refs.independent <= 1)
                               & (refs.persistent == 0) & (refs.jitter0 <= 5))
    totals = refs.groupby(refkeys).sum(numeric_only=True).rename(columns={'references_pass':'pass_directions'})
    totals['mean_pass'] = ((totals.hits >= 674) & (totals.independent <= 8)
                           & (totals.persistent == 0) & (totals.jitter0 <= 40))
    totals['strict_pass'] = totals.mean_pass & (totals.pass_directions == 8)
    for table, index, source, col, threshold in [
        (direction, paired, refs.set_index(paired), 'references_pass', 5),
        (fractions, refkeys, totals, 'mean_pass', 40)
    ]:
        table['references_pass'] = source[col].reindex(pd.MultiIndex.from_frame(table[index])).to_numpy()
        eligible = (table.arm == 'primary') & (table.fraction < 1)
        table['false_only'] = (table.events <= threshold).astype('boolean').where(eligible)
        table['joint'] = table.false_only & table.references_pass
        table.loc[~eligible, 'joint'] = pd.NA
    group = [*refkeys, 'kind', 'fraction']
    active = direction[direction.false_only.notna()]
    counts = active.groupby(group)[['false_only','joint']].sum()
    for gate, column, strict in [('false_only','false_directions','strict_false'),
                                 ('joint','joint_directions','strict_joint')]:
        fractions[column] = counts[gate].reindex(pd.MultiIndex.from_frame(fractions[group])).array
        fractions[strict] = fractions[gate] & (fractions[column] == 8)
    return refs, totals.reset_index()


def crossings(direction, fractions):
    keys = ['site', 'regime', 'rule', 'kind']
    direct = direction[direction.false_only.notna()]
    pooled = fractions[fractions.false_only.notna()]
    cols = [*keys, 'fraction', 'false_only', 'joint']
    strict = pooled[[*keys, 'fraction', 'strict_false', 'strict_joint']].copy()
    strict.columns = cols
    detail = pd.concat([direct[cols].assign(scope=direct.direction),
                        pooled[cols].assign(scope='mean'), strict.assign(scope='strict')],
                       ignore_index=True).sort_values('fraction')
    result = []
    for index, t in detail.groupby([*keys, 'scope']):
        f = t.fraction.to_numpy()
        require(np.array_equal(f, [0,.25,.375,.5,.625,.75]), 'fraction sequence incomplete')
        for gate in ('false_only', 'joint'):
            ok = t[gate].to_numpy(bool)
            fails = np.flatnonzero(~ok)
            stop = fails[0] if len(fails) else len(f)
            reversals = f[1:][~ok[:-1] & ok[1:]]
            result.append([*index, gate, f[stop-1] if stop else None,
                           f[stop] if stop < len(f) else None, ' '.join(map(str,reversals))])
    return pd.DataFrame(result, columns=[*keys,'scope','gate','highest_consecutive',
                                         'first_fail','reversals'])


def subgroups(d, sub, cells):
    # Single-axis descriptive bins. No extra eligibility tests or fitted cutpoints.
    bins = dict(fwhm=[0,2.75,3,3.25,3.5,3.75,np.inf],
                normalized_gap=[0,.25,.5,.75,1,1.25,1.5,np.inf])
    out = []
    for name in ['gap','ratio','noise',*bins]:
        sub['bin'] = (pd.cut(d[name], bins[name], right=False) if name in bins else d[name])
        grouped = sub.groupby(['cell','bin'], observed=True)
        counts = grouped[['fit_failed','no_proposal','missing_score','D_survivors',*RULES]].sum()
        counts['n'] = grouped.size()
        counts['ids'] = grouped.id.nunique()
        require(counts.n.sum() == len(d), 'invalid subgroup range')
        counts['feature'] = name
        out.append(counts.reset_index().join(cells, on='cell').drop(columns='cell'))
    return pd.concat(out, ignore_index=True)[[*KEYS,'feature','bin','n','ids','fit_failed','no_proposal',
                                              'missing_score','D_survivors',*RULES]]


NOTES = """# Full V2.5 development counts

All counts use the scheduled views. One ID contributes repeated views across directions, fractions,
families, sites and regimes. Neither control frequencies nor their pooled counts estimate sky prevalence.

- `references.csv` and `reference_directions.csv` give the four fixed endpoints. Strict passage
  requires all eight directions and the unrounded mean. Mean recovery requires 674/864 or better.
- `by_direction.csv` and `by_fraction.csv` give counts per 108 IDs and over eight directions.
  Events are recovered positives within one pixel or false calls on controls. Calls include positive
  localization misses. Gains and losses are event changes relative to V2.4 (base), so a control
  loss is a false call removed. ID columns count distinct field IDs. `affected_ids.csv` lists them.
- `fit_failed` covers any failed retained A+B or A–C model. `failed_proposed` flags proposals
  affected by such failures. `no_proposal` includes every case without a sky proposal. Explicit no
  and uncertain only count converged cases. Missing score flags nonfinite required scores on proposals.
  Structural blanks on cases without a proposal do not count as score errors. Raw calls survive all
  flags for auditing. Failed fits and missing scores never earn D or E rejection credit.
- `D_survivors` counts valid scored proposals passing D. E rejection includes a failed E gain
  test or a veto after passing both gains. Its rate divides by D survivors only. Blank means none
  reached E. Localization misses are outside these rejection counts.
- Fraction gates are blank for references without fractions, 100% imitations and the 2 px diagnostic
  arm. `references_pass` describes the common 4 px reference endpoints. On eligible challenges,
  `false_only` applies the five-per-108 budget, and `joint` also requires all four reference endpoints.
  In the pooled table these are mean tests. Strict columns additionally require all directions.
- `thresholds.csv` stops at the first failure from zero. A blank highest consecutive fraction means
  failure at zero. A blank first failure means passage through 75%. Reversals are tested fractions
  where passage resumes after failure. No interpolation is used.
- `subgroups.csv` reports event counts per rule in one-dimensional strata, pooled across directions.
  Gap is initial scene separation, ratio is primary/secondary flux, and noise is read noise.
  FWHM is measured at E. Normalized gap is the actual injected offset from sky divided by this
  width. Bins include their left edge. They are descriptive only.
"""


def main(root, dest):
    d, meta, secondary = read(root)
    direction, fractions, affected, sub, cells = summary(d, meta)
    refs, totals = gates(direction, fractions)
    limits = crossings(direction, fractions)
    groups = subgroups(d, sub, cells)
    dest.mkdir(parents=True, exist_ok=True)
    for name, table in [('references', totals), ('reference_directions', refs),
                        ('by_direction', direction), ('by_fraction', fractions),
                        ('affected_ids', affected), ('thresholds', limits), ('subgroups', groups)]:
        table.to_csv(dest / f'{name}.csv', index=False, float_format='%.12g')
    label = 'Secondary numerical replay' if secondary else 'Primary 120-evaluation run'
    (dest / 'README.md').write_text(NOTES.replace('Full V2.5', label + ' • V2.5'), encoding='utf-8')
    print(label, len(d), 'views,', len(direction), 'direction records,', len(limits), 'brackets')
    print(totals[(totals.site == 'center') & (totals.regime == 'regional')].to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    main(args.root, args.destination)

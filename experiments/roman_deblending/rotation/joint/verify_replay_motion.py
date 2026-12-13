"""Join the primary V2.5 checkpoints to the separate 480-evaluation table.

The primary numerical audit must pass first. Unmodified fits must have the
same scores and decisions. For changed fits we regenerate D and E and use
the independent gain equations. Never write into either evidence directory.
"""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import math
from pathlib import Path

from verify_full_motion import (RULES, EMPTY, EXTRA, check_decisions, check_number,
                                j, np, rotate, runner, scores, swap_fixed)


FLAGS = ('sky_status', 'sky_reason', 'fit_failed', 'failed_ab', 'failed_abc',
         'exhausted_ab', 'exhausted_abc')
DEPENDENT = {'sha', 'fit_gap', 'template', 'error', 'proposed', 'D_pass', *EMPTY, *EXTRA, *RULES}


def status(obj, kind, limit):
    case = obj['cases'][kind]
    ab = obj['starts'][case['start']]['fits']
    abc = case['fit']['fits']
    assert set(ab) == set(abc) == {'single', 'fixed', 'sky', 'mixed'}
    ok_ab, ok_abc = (all(m['ok'] for m in fits.values()) for fits in (ab, abc))
    last = [max(m[key] for m in fits.values()) for key, fits in [('steps', ab), ('calls', abc)]]
    assert min(last) > 0 and max(last) <= limit
    sky = j.v.v2.decide(case['fit'], obj['meta']['angle'])
    assert bool(case['fit']['proposed']) == (sky['sky']['status'] == 'yes')
    assert case['fit']['template'] == sky['sky']['model']
    return [sky['sky']['status'], sky['reason'], str(int(not (ok_ab and ok_abc))),
            str(int(not ok_ab)), str(int(not ok_abc)), *(str(int(n == limit)) for n in last)]


def trigger(row, flags):
    parts = [k for k, f in zip(FLAGS[3:], flags[3:]) if f == '1']
    if flags[0] != 'yes':
        parts.append(flags[0])
    elif any(not row[k] or not math.isfinite(float(row[k])) for k in EMPTY+EXTRA):
        parts.append('invalid_score')
    return '+'.join(parts)


def audit_fit(old, new, kinds, blocks, sha, body, counts):
    assert new['primary_sha'] == sha and new['primary_csv_sha'] == body
    assert new['limit'] == 480 and new['blocks'] == blocks
    for key in ('meta', 'center', 'grid', 'cal_sha'):
        assert old[key] == new[key]
    assert set(new['cases']) == kinds
    assert set(new['starts']) == {old['cases'][k]['start'] for k in kinds}
    refits = {key for key in new['starts'] if any(
        not m['ok'] or m['steps'] == 120 for m in old['starts'][key]['fits'].values())}
    assert sorted(new['retried_ab']) == sorted(refits)
    for key in set(new['starts'])-refits:
        assert old['starts'][key] == new['starts'][key]
    counts['ABC_cases'] += len(kinds)
    counts['AB_cases'] += len(refits)
    fits = [new['starts'][key] for key in refits]
    for kind in kinds:
        case = new['cases'][kind]
        assert case['pixels'] == old['cases'][kind]['pixels']
        assert case['start'] == old['cases'][kind]['start']
        fits.append(case['fit'])
    for fit in fits:
        for model in fit['fits'].values():
            assert np.isfinite([model['bic'], *model['p']]).all()
            counts['retained'] += 1
            counts['failed'] += int(not model['ok'])
            counts['discarded_failed_starts'] += max(0, model.get('failed_starts', 0)-int(not model['ok']))


def check_changed(record, row, cache):
    kind = row['kind']
    meta = record['meta']
    if 'frame' not in cache:
        cache['frame'] = runner.scene(meta['id'], meta['regime'], meta['site'], True)[2]
    frame = cache['frame']
    fit = record['cases'][kind]['fit']
    noise = meta['noise']
    if kind not in cache:
        d = frame(kind, 3)[0]
        swap = swap_fixed(fit)
        dg = scores(fit, swap, noise, d, j.p.ZERO, np.array(record['center']['q']), 'D')
        cache[kind] = swap, dg, j.p.digest(d.tobytes())
    swap, dg, dh = cache[kind]
    shift = j.det.shift(int(row['shift']), row['direction'])
    e = frame(kind, 4, shift, float(row['fraction'] or 0))[0]
    assert dh == row['D_hash'] and j.p.digest(e.tobytes()) == row['E_hash']
    q = record['grid'][row['shift']+'_'+row['direction']]['q']
    eg = scores(fit, swap, noise, e, shift, np.array(q), 'E')
    assert row['template'] == fit['template']
    z = np.array(fit['fits'][fit['template']]['p'])
    check_number(row['error'], np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset']))
    loc = np.array([float(row['source_x']), float(row['source_y'])])
    check_number(row['fit_gap'], np.linalg.norm(loc-z[5:7]-rotate(z[7:9], -90)-shift))
    check_decisions(row, fit, dg, eg, Counter())


def verify(primary, secondary):
    if not __debug__:
        raise ValueError('enable assertions')
    hashes = {}
    for line in (secondary/'SHA256SUMS').read_text().splitlines():
        token, name = line.split('  ')
        assert name == Path(name).name and name not in hashes
        assert token == runner.digest_file(secondary/name)
        hashes[name] = token
    assert set(hashes) | {'SHA256SUMS'} == {p.name for p in secondary.iterdir()}
    counts, expected_files = Counter(), {'changes.csv', 'views.csv', 'states.csv', 'counts.json'}
    distinct = 0
    with (secondary/'views.csv').open(newline='') as data, (secondary/'changes.csv').open(newline='') as changes:
        rows = csv.DictReader(data)
        events = csv.reader(changes)
        next(events)
        for regime, site in runner.SECTIONS:
            for i in range(216):
                name = f'{i:03}_{regime}_{site}'
                cal, sha, body = json.loads((primary/(name+'.done')).read_bytes())
                old = j.p.read(primary/(name+'.fit'), sha)
                raw = (primary/(name+'.csv.gz')).read_bytes()
                assert old['cal_sha'] == cal and j.p.digest(raw) == body
                reader = csv.DictReader(io.StringIO(gzip.decompress(raw).decode()))
                original = list(reader)
                assert len(original) == (8 if i < 108 else 320)
                assert rows.fieldnames == reader.fieldnames+list(FLAGS)+['replay_reason', 'primary_sha']
                fixed = set(reader.fieldnames)-DEPENDENT
                before = {kind: status(old, kind, 120) for kind in old['cases']}
                why = [trigger(row, before[row['kind']]) for row in original]
                kinds = {row['kind'] for row, reason in zip(original, why) if reason}
                blocks = [int(row['block']) for row, reason in zip(original, why) if reason]
                cache = {}
                if kinds:
                    path = secondary/(name+'.fit')
                    expected_files.add(path.name)
                    token = hashes[path.name]
                    new = j.p.read(path, token)
                    audit_fit(old, new, kinds, blocks, sha, body, counts)
                    after = {kind: status(new, kind, 480) for kind in kinds}
                    modified = {k for k in kinds if old['cases'][k] != new['cases'][k]}
                for a, reason in zip(original, why):
                    b = next(rows)
                    k = a['kind']
                    f = before[k]
                    g = after[k] if reason else f
                    counts['rows'] += 1
                    assert b['primary_sha'] == a['sha'] == sha
                    assert b['replay_reason'] == reason and [b[key] for key in FLAGS] == g
                    assert int(b['proposed']) == (g[0] == 'yes') and None not in b
                    if not reason:
                        assert a.items() <= b.items(), (name, a['block'])
                        continue
                    assert b['sha'] == token
                    counts['replayed'] += 1
                    counts['trigger:'+reason] += 1
                    counts['resolved_numerical_views'] += int(f[2] == '1' and g[2] == '0')
                    counts['changed_proposals'] += int(a['proposed'] != b['proposed'])
                    if k in modified or 'invalid_score' in reason:
                        assert all(a[key] == b[key] for key in fixed)
                        check_changed(new, b, cache)
                        distinct += 1
                    else:
                        assert dict(a, sha=token).items() <= b.items()
                    rules = [rule for rule in RULES if a[rule] != b[rule]]
                    for rule in rules:
                        label = ('positive:' if k == 'positive' else 'control:')+rule
                        counts['call_changes:'+label] += 1
                        counts['call_delta:'+label] += int(b[rule])-int(a[rule])
                    if rules or f != g or a['proposed'] != b['proposed']:
                        assert next(events) == [name, k, a['block'], a['direction'], a['fraction'],
                                                reason, f[0], g[0], f[2], g[2], '|'.join(rules), sha, token]
        assert next(rows, None) is None and next(events, None) is None
    assert set(hashes) == expected_files
    assert counts['rows'] == 425088
    assert dict(counts, primary_manifest=runner.digest_file(primary/'SHA256SUMS'), retry_limit=480
                ) == json.loads((secondary/'counts.json').read_bytes())
    return dict(joined=counts['rows'], replayed=counts['replayed'], rescored_views=distinct,
                untouched=counts['rows']-counts['replayed'], retry_files=len(hashes)-4,
                manifest_sha256=runner.digest_file(secondary/'SHA256SUMS'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('primary', type=Path)
    cli.add_argument('secondary', type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.primary, args.secondary), indent=2))

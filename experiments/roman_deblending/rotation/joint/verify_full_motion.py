"""Independent numerical audit of the primary V2.5 development run.

Regenerate images with the frozen simulator. Check fitted BICs from pixels and
sealed parameters without refitting. Recompute the confirmation scores and
all eight rules with the independent pilot equations. Read one checkpoint
at a time per worker. With --follow, wait for its atomic receipt and finally
require the assembled table and SHA-256 manifest before reporting success.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
import json
import math
import os
from pathlib import Path
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'

from verify_motion_scores import (RULES, EXTRA, close, j, np, optical, plan,
                                  runner, scores, spot, swap_fixed)

MODELS = ('single', 'fixed', 'sky', 'mixed')
EMPTY = ('D_single', 'D_fixed', 'E_single', 'E_fixed')
SOURCES = ('motion_runner', 'plan_motion', 'joint_v25', 'joint_v24', 'calibration_v24',
           'displacement_v24', 'joint_v23', 'joint_v22', 'joint_v21', 'joint_v2',
           'joint_fit', 'fine_v24', 'compare_close', 'compare_v2', '../rotation')


def wait_for(path, follow):
    deadline = time.monotonic() + 1800
    while not path.is_file():
        if not follow or time.monotonic() >= deadline:
            raise FileNotFoundError(path)
        time.sleep(1)


def check_number(value, expected, tol=1e-9):
    value = float(value)
    if not math.isfinite(value) or not math.isclose(value, expected, abs_tol=tol, rel_tol=1e-11):
        raise ValueError('nonfinite or different value', value, expected)


def rotate(xy, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    x, y = xy
    return np.array([c*x-s*y, s*x+c*y])


def check_fit(fit, frames, q, meta, counts):
    """The A+B initializer includes a Gaussian normalizer. A+B+C omits it."""
    variance = 100 + meta['noise']**2 + np.maximum(frames-1000, 0)
    norm = np.log(2*math.pi*variance).sum() if len(frames) == 2 else 0.
    angles = (0, meta['angle'], -30)
    models = fit['fits']
    assert set(models) == set(MODELS)
    check_number(fit['beta'], q[3])
    for model, m in models.items():
        z = np.asarray(m['p'])
        assert np.isfinite(z).all() and 1 <= m.get('steps', m.get('calls')) <= 120
        close(z[1:4], q[:3])
        image = z[0] + spot(z[5:7], z[4], q)
        if model in ('fixed', 'mixed'):
            image += spot(z[5:7]+z[7:9], z[9], q)
        prediction = np.tile(image, (len(frames), 1, 1))
        if model in ('sky', 'mixed'):
            for k in range(len(frames)):
                prediction[k] += spot(z[5:7]+rotate(z[7:9], angles[k]), z[-1], q)
        chi2 = ((prediction-frames)**2 / variance).sum()
        check_number(m['bic'], norm+chi2+(len(z)-3)*math.log(frames.size), 1e-8)
        counts['retained'] += 1
        counts['failed_starts'] += m.get('failed_starts', 0)
        counts['failed'] += int(not m['ok'])
    winner = min(MODELS, key=lambda name: models[name]['bic'])
    template = min(('sky', 'mixed'), key=lambda name: models[name]['bic'])
    p = models[winner]['p']
    bic = models[template]['bic']
    proposed = (all(m['ok'] for m in models.values()) and not models[winner]['boundary']
                and (winner == 'single' or max(p[9:]) < p[4])
                and models['single']['bic']-bic > 10 and models['fixed']['bic']-bic > 6)
    assert meta['angle'] in (10, 20, 40) or abs(math.sin(math.radians(meta['angle']/2))) > 1e-10
    assert fit['template'] == template and fit['proposed'] == proposed


def check_positions(record, meta, truth, stars, blocks, counts):
    site = meta['site']
    here = np.array(plan.SITES[site], float)
    assert len(stars) == 6
    for star, loc in zip(stars, j.cal.SITES):
        close(star['site'], loc)
        close(star['truth'], truth(loc))
    if site == 'center':
        regenerated = j.cal.stars(meta['seed'], meta['noise'], truth)
        for star, other in zip(stars, regenerated):
            for name in ('observed', 'q', 'cov'):
                close(star[name], other[name])
            counts['calibration_stars'] += 1
    q0 = optical(record['center'], stars, here)
    grid = {}
    for dist, dr in {(b['shift'], b['direction']) for b in blocks}:
        delta = j.det.shift(dist, dr)
        close(delta, rotate([dist, 0], 45*plan.DIRECTIONS.index(dr)))
        point = here+delta
        q = optical(record['grid'][f'{dist}_{dr}'], stars, point)
        grid[dist, dr] = (delta, q, j.cal.optics(q)[0], j.cal.optics(truth(point))[0])
    assert len(grid) == len(record['grid'])
    counts['calibration_sites'] += 1+len(grid)
    return q0, grid


def check_cases(record, meta, frame, stars, q0, counts):
    states, seen = {}, set()
    median = np.median([s['q'] for s in stars], axis=0)
    for kind, case in record['cases'].items():
        frames = np.stack([frame(kind, k)[0] for k in range(3)])
        assert j.p.digest(frames.tobytes()) == case['pixels']
        key = j.p.digest(frames[:2].tobytes())
        assert key == case['start']
        if key not in seen:
            check_fit(record['starts'][key], frames[:2], median, meta, counts)
            seen.add(key)
        fit = case['fit']
        check_fit(fit, frames, q0, meta, counts)
        z = np.array(fit['fits'][fit['template']]['p'])
        err = np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset'])
        d_obs = frame(kind, 3)[0]
        if kind == 'positive' and meta['positive'] == 'sky':
            for k, obs in enumerate((*frames, d_obs)):
                assert np.array_equal(obs, frame('alias', k)[0])
        swapped = swap_fixed(fit)
        d = scores(fit, swapped, meta['noise'], d_obs, j.p.ZERO, q0, 'D')
        target = z[5:7]+rotate(z[7:9], -90)
        states[kind] = fit, swapped, d, j.p.digest(d_obs.tobytes()), err, target
        counts['cases'] += 1
    assert seen == set(record['starts'])
    return states


def check_decisions(row, fit, d, e, counts):
    if fit['proposed']:
        assert set(d) | set(e) == set(EMPTY+EXTRA)
        for name, expected in {**d, **e}.items():
            check_number(row[name], expected, 1e-8)
        counts['proposed_views'] += 1
    else:
        # Empty gains and three NaN sentinels are required only without a proposal.
        assert all(row[k] == '' for k in EMPTY)
        assert all(math.isnan(float(row[k])) for k in EXTRA)
        counts['expected_blank_scores'] += len(EMPTY)
        counts['expected_nan_scores'] += len(EXTRA)
        counts['unproposed_views'] += 1
    pass_d = bool(d) and min(d.values()) > 10
    assert int(row['D_pass']) == pass_d
    base = pass_d and min(e['E_single'], e['E_fixed']) > 10
    for rule in RULES:
        keep = (base and ('L' not in rule or e['local'] > 0)
                and ('S' not in rule or e['swapped'] > 10)
                and ('T' not in rule or e['track'] > 10))
        assert int(row[rule]) == keep, (row['id'], row['block'], rule)
    counts['views'] += 1
    counts['decisions'] += len(RULES)


def check_chunk(folder, i, regime, site, blocks, follow=False, full=True):
    prefix = folder/f'{i:03}_{regime}_{site}'
    receipt = prefix.with_suffix('.done')
    wait_for(receipt, follow)
    cal_sha, sha, rows_sha = json.loads(receipt.read_bytes())
    record = j.p.read(prefix.with_suffix('.fit'), sha)
    assert record['cal_sha'] == cal_sha
    stars = j.p.read(folder/f'{i:03}_{regime}.cal', cal_sha)
    raw = prefix.with_suffix('.csv.gz').read_bytes()
    assert j.p.digest(raw) == rows_sha
    rows = csv.DictReader(io.StringIO(gzip.decompress(raw).decode()))
    counts = Counter(chunks=1)
    meta, truth, frame = runner.scene(i, regime, site, full=full)
    assert meta['seed'] == (150260000 if full else 150269000)+i
    assert record['meta'] == json.loads(json.dumps(meta, default=lambda x: x.tolist()))
    assert set(record['cases']) == {b['kind'] for b in blocks}
    q0, grid = check_positions(record, meta, truth, stars, blocks, counts)
    states = check_cases(record, meta, frame, stars, q0, counts)
    rng = np.random.default_rng([meta['seed'], 304])
    angle = rng.uniform(0, 360)
    jitter = rotate([.3, 0], angle)
    independent = meta['center']+rotate([rng.uniform(2, 9), 0], angle)
    sky0 = meta['center']+rotate(meta['offset'], -90)
    fixed = meta['center']+meta['offset']
    partial = meta['center']+rotate(meta['offset'], -67.5)
    for row, b in zip(rows, blocks, strict=True):
        assert None not in row and None not in row.values()
        for k in ('id', 'seed', 'cell', 'positive', 'gap', 'angle', 'ratio', 'noise'):
            assert row[k] == str(meta[k]), k
        for k, value in b.items():
            if k not in ('first_seed', 'fields'):
                assert row[k] == ('' if value is None else str(value)), (k, row[k], value)
        kind, dist, dr, frac = b['kind'], b['shift'], b['direction'], b['fraction']
        fit, swapped, d, dhash, err, target = states[kind]
        assert row['sha'] == sha and row['D_hash'] == dhash
        assert int(row['proposed']) == fit['proposed'] and row['template'] == fit['template']
        delta, q, width, true_width = grid[dist, dr]
        obs, _ = frame(kind, 4, delta, frac or 0.)
        assert row['E_hash'] == j.p.digest(obs.tobytes())
        alias = kind == 'positive' and meta['positive'] == 'sky'
        assert int(row['alias']) == alias
        if alias:
            assert np.array_equal(obs, frame('alias', 4, delta)[0])
            counts['aliases'] += 1
        sky = sky0+delta
        if kind in plan.FAMILIES:
            loc = (partial if kind == 'partial_roll' else sky0)+jitter+frac*delta
            check_number(row['nominal_gap'], dist*(1-frac))
            counts['motion_views'] += 1
        else:
            loc = {'positive': sky, 'independent': independent, 'persistent': fixed}[kind]
        gap = np.linalg.norm(loc-sky)
        flux = meta['flux']/meta['ratio']*{'faint_wide': .5, 'bright_narrow': 1.5}.get(kind, 1.)
        for k, expected in dict(dx=delta[0], dy=delta[1], source_x=loc[0], source_y=loc[1],
                                source_flux=flux, injected_gap=gap, error=err,
                                fit_gap=np.linalg.norm(loc-target-delta), fwhm=width,
                                true_fwhm=true_width, normalized_gap=gap/width).items():
            check_number(row[k], expected)
        e = scores(fit, swapped, meta['noise'], obs, delta, q, 'E')
        check_decisions(row, fit, d, e, counts)
    failures = []
    for tag, data in {**record['starts'], **record['cases']}.items():
        for model, m in data.get('fit', data)['fits'].items():
            if not m['ok']:
                failures.append([prefix.name, tag, model])
    return counts, failures, runner.digest_file(receipt)


def audit_job(job):
    folder, i, r, s, follow = job
    try:
        return check_chunk(folder, i, r, s, SCHEDULE[r, s, i < 108], follow)
    except Exception as exc:
        raise ValueError(f'audit failed on {i:03}_{r}_{s}') from exc


def init_worker(grouped):
    global SCHEDULE
    SCHEDULE = grouped


def verify_assembly(folder, receipt_hashes, counts, failures):
    """Bind the streamed numeric audit to the immutable table and manifest."""
    expected = {'run.json', 'counts.json', 'views.csv'}
    hashes = {}
    with (folder/'views.csv').open('rb') as table:
        header = None
        for prefix, seal in receipt_hashes.items():
            receipt = folder/(prefix+'.done')
            assert runner.digest_file(receipt) == seal
            cal_sha, sha, rows_sha = json.loads(receipt.read_bytes())
            cal_name = prefix.rsplit('_', 1)[0]+'.cal'
            assert hashes.setdefault(cal_name, cal_sha) == cal_sha
            hashes.update({receipt.name: seal, prefix+'.fit': sha, prefix+'.csv.gz': rows_sha})
            head, body = gzip.decompress((folder/(prefix+'.csv.gz')).read_bytes()).split(b'\n', 1)
            if header is None:
                header = head
                assert table.readline() == head+b'\n'
            assert head == header and table.read(len(body)) == body
        assert not table.read(1)
    expected.update(hashes)
    assert expected | {'SHA256SUMS'} == {p.name for p in folder.iterdir()}
    lines = (folder/'SHA256SUMS').read_text().splitlines()
    assert len(lines) == len(expected)
    for line, name in zip(lines, sorted(expected), strict=True):
        digest = runner.digest_file(folder/name)
        assert line == f'{digest}  {name}' and digest == hashes.get(name, digest), name
    stated = json.loads((folder/'counts.json').read_bytes())
    assert stated.pop('failure_records') == failures
    keys = {'views', 'aliases', 'retained', 'failed', 'failed_starts', 'decisions'}
    assert stated == {k: counts[k] for k in keys}
    return len(lines)


def verify(folder, workers=6, follow=False):
    if not __debug__:
        raise ValueError('enable assertions')
    wait_for(folder/'run.json', follow)
    run = json.loads((folder/'run.json').read_bytes())
    assert run['mode'] == 'development' and run['schedule'] == runner.SCHEDULE_SHA
    assert run['source'] == {m: runner.digest_file(runner.ROOT/(m+'.py')) for m in SOURCES}
    grouped = defaultdict(list)
    for b in runner.schedule():
        positive = b['kind'] == 'positive'
        assert b['first_seed'] == (150260000 if positive else 150260108) and b['fields'] == 108
        grouped[b['regime'], b['site'], positive].append(b)
    assert len(grouped) == 24 and len(set(runner.SECTIONS)) == len(runner.SECTIONS) == 12
    jobs = [(folder, i, r, s, follow) for r, s in runner.SECTIONS for i in range(216)]
    total, receipts, failures = Counter(), {}, []
    with ProcessPoolExecutor(workers, initializer=init_worker, initargs=(grouped,)) as pool:
        for job, result in zip(jobs, pool.map(audit_job, jobs), strict=True):
            _, i, r, s, _ = job
            counts, failed, receipt_hash = result
            assert counts['views'] == (8 if i < 108 else 320)
            total.update(counts)
            receipts[f'{i:03}_{r}_{s}'] = receipt_hash
            failures.extend(failed)
            if i == 215:
                print('audited', r, s, total['views'], 'views', file=sys.stderr, flush=True)
    assert len(receipts) == total['chunks'] == 2592
    assert total['calibration_stars'] == 3888 and total['calibration_sites'] == 33696
    assert total['cases'] == 10368 and total['motion_views'] == 393984
    assert total['views'] == 425088 and total['decisions'] == 3400704
    assert total['aliases'] == 5184 and total['failed'] == len(failures)
    assert total['proposed_views']+total['unproposed_views'] == total['views']
    wait_for(folder/'SHA256SUMS', follow)
    total['manifest_files'] = verify_assembly(folder, receipts, total, failures)
    return dict(total, missing_views=0, unexpected_nonfinite_scores=0,
                manifest_sha256=runner.digest_file(folder/'SHA256SUMS'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--follow', action='store_true', help='wait for committed checkpoints')
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.workers, args.follow), sort_keys=True, indent=2))

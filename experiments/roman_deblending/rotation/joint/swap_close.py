"""Post hoc fixed-label and unshifted-track tests on the original 4 px replays.

Each test adds one veto to the archived decision. Neither test alters a fit.
The unshifted track uses the fitted rotation and central optics. It tests a
specific failure mechanism in these simulations and has no independent power
estimate yet.
"""
import csv
import gzip
import json
import lzma
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from fine_v24 import cal, det, kinds, p, scene, v

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'fine_evidence'
OUTPUT = HERE / 'close_swap'


def swap_fixed(fit):
    """Exchange the two centres and peak amplitudes of the fixed model."""
    alt = deepcopy(fit)
    f = alt['fits']['fixed']['p']
    f[5:7] = np.add(f[5:7], f[7:9]).tolist()
    f[7:9] = np.negative(f[7:9]).tolist()
    f[4], f[9] = f[9], f[4]
    return alt


def track_null(fit, shift, q):
    """Keep E primary and fixed terms. Rotate but do not translate the secondary."""
    m = fit['template']
    z = np.array(fit['fits'][m]['p'])
    center = z[5:7] + v.rot(-90) @ z[7:9] - np.rint(shift)
    reduced = deepcopy(fit)
    reduced['fits'][m]['p'][-1] = 0.
    other = p.prediction(reduced, m, shift, -90, q)
    return other + v.old.model(np.r_[0, z[1:4], z[-1], center], beta=fit['beta'])


def gain(obs, pred, null, noise):
    var = 100 + noise**2 + np.maximum(null - 1000, 0)
    return float(np.sum(((obs - null)**2 - (obs - pred)**2) / var))


def compare(fit, alt, shift, q, obs, noise, row):
    pred = p.prediction(fit, fit['template'], shift, -90, q)
    for m in ('fixed', 'single'):
        base = p.prediction(fit, m, shift, -90, q)
        np.testing.assert_allclose(gain(obs, pred, base, noise), float(row['E_' + m]),
                                   atol=1e-8, rtol=1e-10)
    swapped = p.prediction(alt, 'fixed', shift, -90, q)
    track = track_null(fit, shift, q)
    return gain(obs, pred, swapped, noise), gain(obs, pred, track, noise)


def audit():
    stars = defaultdict(list)
    with lzma.open(SOURCE / 'stars.jsonl.xz', 'rt') as stream:
        for line in stream:
            r = json.loads(line)
            assert r['star'] == len(stars[r['id']])
            stars[r['id']].append(r['q'])
    records = {}
    with lzma.open(SOURCE / 'decisions.csv.xz', 'rt') as stream:
        for r in csv.DictReader(stream):
            if float(r['distance']) == 4 and r['method'] == 'bilinear':
                key = (int(r['id']), r['kind'], r['direction'])
                assert key not in records
                records[key] = r
    assert len(records) == 576 * 8
    with ZipFile(SOURCE / 'fits.zip') as archive:
        for i in range(252):
            raw = archive.read(f'{i:03}.abc')
            cases = json.loads(gzip.decompress(raw))
            assert set(cases) == set(kinds(i))
            for kind, case in cases.items():
                info, _, frame = scene(i, kind)
                fit = case['fit']
                f = fit['fits']['fixed']['p']
                alt = swap_fixed(fit)
                # Same fixed model at all zero-translation exposures A through D.
                q0 = [*f[1:4], fit['beta']]
                np.testing.assert_allclose(p.prediction(fit, 'fixed', p.ZERO, 90, q0),
                                           p.prediction(alt, 'fixed', p.ZERO, 90, q0),
                                           rtol=1e-12, atol=1e-9)
                for dr in det.DIRECTIONS:
                    row = records[i, kind, dr]
                    assert row['sha'] == p.digest(raw)
                    shift = det.shift(4, dr)
                    q = cal.weights('bilinear', shift) @ np.asarray(stars[i])
                    obs = frame(4, shift)
                    assert row['E_hash'] == p.digest(obs.tobytes())
                    swap = track = None
                    if fit['proposed']:
                        swap, track = compare(fit, alt, shift, q, obs, info['noise'], row)
                    # Score recoveries on positive rows, false calls on controls.
                    old = int(row['hit' if kind in ('sky', 'mixed', 'stress') else 'call'])
                    yield dict(id=i, kind=kind, direction=dr, proposed=int(fit['proposed']),
                               fixed_first_fainter=int(f[4] < f[9]), E_fixed=row['E_fixed'],
                               E_swap=swap, E_track=track, original=old,
                               add_swap=int(old and swap > 10), add_track=int(old and track > 10))


def main():
    if not __debug__:
        raise ValueError('enable assertions')
    rows = list(audit())
    assert len(rows) == 4608
    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / 'audit.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    totals = defaultdict(Counter)
    for r in rows:
        totals[r['kind']].update({k: r[k] for k in ('original', 'add_swap', 'add_track')})
    for kind, stats in totals.items():
        print(kind, dict(stats))


if __name__ == '__main__':
    main()

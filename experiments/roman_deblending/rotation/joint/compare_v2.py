"""Paired synthetic V1 and V2 development comparison. No field input files."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import csv
import hashlib
import itertools
import json
import platform
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import scipy
import joint_v2 as v2

v1 = v2.v1
GROUPS = ('sky', 'mixed', 'single', 'fixed', 'blank', 'transient_A',
          'transient_B', 'transient_C', 'vanished')
GRID = tuple(itertools.product((3, 5, 8), (10, 20, 40), (3, 8, 12),
                               (1.9, 3.), (4000, 8000), (6, 12)))
N = len(GRID)*len(GROUPS)
SCALES = dict(exact=1., wide=1.09, narrow=.91)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False).encode()


def write(path, raw):
    temp = path.with_suffix(path.suffix+'.part')
    temp.write_bytes(raw)
    temp.replace(path)


def modes(i):
    k = i//len(GROUPS)
    # Cycle over noise/flux pairs independently of any observed outcomes.
    return ['free', *SCALES] if k % 4 == (k//4 + k//8) % 4 else ['free']


def scene(i):
    if not 0 <= i < N:
        raise ValueError('invalid disposable field number')
    block, kind = divmod(i, len(GROUPS))
    gap, angle, ratio, beta, flux, noise = GRID[block]
    group = GROUPS[kind]
    seed = 83000000+i
    rng = np.random.default_rng([seed, 0])
    origin = rng.uniform(-.45, .45, 2)
    offset = v1.rot(rng.uniform(0, 360)) @ [gap, 0.]
    width, axis, theta = rng.uniform(2.6, 4), rng.uniform(.75, 1), rng.uniform(0, 180)
    mix = float(rng.choice([.5, 1., 2.])) if group == 'mixed' else 1.
    transform = v1.rot(-theta)
    widths = np.array([width, width*axis])
    c = 2*np.sqrt(2**(1/3)-1)
    T = np.linalg.cholesky(transform.T @ np.diag((c/widths)**2) @ transform).T
    shape = np.array([T[0, 0], T[1, 1], T[0, 1]])
    info = dict(id=i, seed=seed, group=group, angle=angle, ratio=ratio, flux=flux,
                gap=gap, beta=beta, noise=noise, major=width, minor=width*axis,
                theta=theta, mix=mix, x=origin[0], y=origin[1],
                dx=offset[0], dy=offset[1])

    def profile(loc):
        scale = widths/(2*np.sqrt(2**(1/beta)-1))
        xy = np.stack([v1.ref.X-loc[0], v1.ref.Y-loc[1]]).reshape(2, -1)
        uv = transform @ xy / scale[:, None]
        psf = (1 + (uv**2).sum(axis=0))**(-beta)
        return psf.reshape(27, 27)/psf.sum()

    def frame(k):
        if k not in (0, 1, 2):
            raise ValueError('invalid exposure')
        gen = np.random.default_rng([seed, k+1])
        signal = (0 if group == 'blank' else flux)*profile(origin)
        if group in ('sky', 'mixed') or (group == 'vanished' and k < 2):
            signal += flux/ratio*profile(origin+v1.rot((0, angle, -30)[k]) @ offset)
        if group in ('fixed', 'mixed') or group == 'transient_'+'ABC'[k]:
            signal += mix*flux/ratio*profile(origin+offset)
        return gen.poisson(100+signal)+gen.normal(900, noise, (27, 27))
    return info, frame, shape


def score(info, mode, blob, sha, C):
    outcome = v2.confirm(blob, sha, C)
    record = json.loads(blob)
    data = json.loads(record['v1'])
    joint = data['joint']
    q = record['v2']
    sky = q['sky']
    art = q['artifact']
    gains = outcome['gains']
    old_pre = joint['choice'] in v2.SKY
    new_pre = sky['status'] == 'yes'
    old = outcome['v1_label'] in v2.SKY
    new = outcome['confirmed']
    single_check = new_pre and gains[data['null']] > v2.C_GAIN
    path = dict(v1=old, family_only=single_check, dual_only=old_pre and new, v2=new)
    error = None
    if new_pre and info['group'] in ('sky', 'mixed'):
        p = joint['fits'][sky['model']]['p']
        truth = [info['x']+info['dx'], info['y']+info['dy']]
        error = float(np.linalg.norm(np.add(p[5:7], p[7:9])-truth))
    row = dict(**info, mode=mode, sha=sha, ab=data['ab_hash'], c=digest(C.tobytes()),
               v1_pre=int(old_pre), v2_pre=int(new_pre), v1_choice=joint['choice'],
               v1_reason=joint['reason'], v1_null=data['null'], v1_c=outcome['v1_gain'],
               winner=q['winner'], model=sky['model'], sky=sky['status'],
               artifact=art['status'], reason=q['reason'], error=error,
               sky_vs_single=sky['delta']['single'], sky_vs_fixed=sky['delta']['fixed'],
               artifact_vs_single=art['delta']['single'], artifact_vs_sky=art['delta']['sky'],
               c_single=gains.get('single'), c_fixed=gains.get('fixed'),
               veto='+'.join(outcome['veto']))
    for label, call in path.items():
        row[label+'_call'] = int(call)
        row[label+'_hit'] = int(call and error is not None and error <= 1.)
    return row


def process(job):
    folder, i = job
    directory = folder/f'{i:04}'
    directory.mkdir(exist_ok=True)
    receipt = directory/'rows.json'
    checksum = directory/'rows.sha256'
    if checksum.exists():
        raw = receipt.read_bytes()
        if digest(raw) != checksum.read_text():
            raise ValueError('changed receipt')
        rows = json.loads(raw)
        if [r['mode'] for r in rows] != modes(i):
            raise ValueError('mode mismatch')
        for r in rows:
            if r['id'] != i or digest((directory/(r['mode']+'.ab')).read_bytes()) != r['sha']:
                raise ValueError('changed sealed prediction')
        return rows
    info, frame, shape = scene(i)
    A, B = frame(0), frame(1)
    frozen = []
    for mode in modes(i):
        fixed = None if mode == 'free' else shape/SCALES[mode]
        raw, sha = v2.seal(A, B, info['angle'], info['noise'], fixed)
        path = directory/(mode+'.ab')
        write(path, raw)
        frozen.append((mode, path, sha))
    C = frame(2)
    rows = [score(info, mode, path.read_bytes(), sha, C) for mode, path, sha in frozen]
    raw = encode(rows)
    write(receipt, raw)
    write(checksum, digest(raw).encode())
    return rows


def run(folder, workers):
    folder.mkdir(exist_ok=True, parents=True)
    sources = [Path(p) for p in (__file__, v2.__file__, v1.__file__, v1.ref.__file__)]
    stamp = encode(dict(python=platform.python_version(), scipy=scipy.__version__,
                        numpy=np.__version__, codes={p.name:digest(p.read_bytes()) for p in sources}))
    meta = folder/'manifest.json'
    if meta.exists() and meta.read_bytes() != stamp:
        raise ValueError('code or runtime changed, use a fresh directory')
    if not meta.exists() and any(folder.iterdir()):
        raise ValueError('nonempty directory without provenance')
    write(meta, stamp)
    with ProcessPoolExecutor(workers) as pool:
        rows = [r for group in pool.map(process, ((folder, i) for i in range(N))) for r in group]
    if len(rows) != 3402 or len(set((r['id'], r['mode']) for r in rows)) != len(rows):
        raise ValueError('incomplete or duplicate records')
    tmp = folder/'summary.tmp'
    with tmp.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=sorted(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    tmp.replace(folder/'summary.csv')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    start = time.perf_counter()
    run(args.directory, args.workers)
    print(f'{N} disposable fields in {time.perf_counter()-start:.1f}s')

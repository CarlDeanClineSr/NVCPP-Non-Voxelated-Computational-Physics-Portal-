"""Audit every paired record from the development grid without re-running fits."""
from pathlib import Path
import argparse
import csv
import json
import math
import compare_v2 as run
import summarize_v2 as stats
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(folder):
    by_mode = stats.read_rows(folder / 'summary.csv')
    require(len(by_mode['free']) == run.N, 'missing fields')
    require(sum(map(len, by_mode.values())) == 3402, 'missing rows')
    count = 0
    for i in range(run.N):
        info, frame, _ = run.scene(i)
        A, B, C = (frame(k) for k in range(3))
        ab = run.digest(np.stack((A,B)).tobytes())
        directory = folder/f'{i:04}'
        raw = (directory/'rows.json').read_bytes()
        require(run.digest(raw) == (directory/'rows.sha256').read_text(), 'changed rows')
        rows = json.loads(raw)
        require([r['mode'] for r in rows] == run.modes(i), 'unexpected optical modes')
        for r in rows:
            mode = r['mode']
            for key in info:
                require(r[key] == info[key], 'inconsistent field metadata')
            require(r['ab'] == ab and r['c'] == run.digest(C.tobytes()), 'changed pixels')
            packed = (directory/(mode+'.ab')).read_bytes()
            require(run.digest(packed) == r['sha'], 'seal mismatch')
            frozen = json.loads(packed)
            old = frozen['v1'].encode()
            require(run.digest(old) == frozen['v1_sha'], 'V1 seal mismatch')
            obj = json.loads(old)
            require(obj['ab_hash'] == ab and frozen['repeat_angle'] == -30, 'input mismatch')
            fits = obj['joint']['fits']
            m = min(('sky','mixed'), key=lambda k:fits[k]['bic'])
            require(m == r['model'], 'changed companion template')
            if r['v2_pre']:
                require(fits['single']['bic']-fits[m]['bic'] > 10 and
                        fits['fixed']['bic']-fits[m]['bic'] > 6, 'proposal failed BIC')
                pred = run.v1.image(np.array(fits[m]['p']), m, -30)
                for name in ('single','fixed'):
                    base = run.v1.image(np.array(fits[name]['p']), name, -30)
                    var = 100 + info['noise']**2 + (base-1000).clip(min=0)
                    gain = np.sum((pred-base)*(2*C-pred-base)/var)
                    require(math.isclose(gain,r['c_'+name],rel_tol=1e-10,abs_tol=1e-9), 'C gain mismatch')
            check = run.score(info, mode, packed, r['sha'], C)
            require(check == r, 'changed decisions')
            ref = by_mode[mode][str(i)]
            require(set(ref)==set(r) and all(str(ref[k]) == ('' if v is None else str(v))
                    for k,v in r.items()), 'summary mismatch')
            count += 1
    return count


def effects(folder):
    with (folder/'summary.csv').open(newline='') as f:
        main = [r for r in csv.DictReader(f) if r['mode']=='free']
    lines = ['# Which rule changed the results?', '',
             'All rows use the same 432 injected fields and 1,512 controls. Only the two decision rules change. A control with a moving source that vanishes in C tests persistence.', '',
             '| A+B rule | C rule | Recovered | Gained vs V1 | Lost vs V1 | False calls |',
             '|---|---|---:|---:|---:|---:|']
    for key, family, dual in [('v1','V1','One'),('family_only','V2','One'),
                              ('dual_only','V1','Both'),('v2','V2','Both')]:
        pos = [r for r in main if r['group'] in stats.POSITIVE]
        hits = {r['id'] for r in pos if int(r[key+'_hit'])}
        old = {r['id'] for r in pos if int(r['v1_hit'])}
        false = sum(int(r[key+'_call']) for r in main if r['group'] in stats.CONTROL)
        lines.append(f'| {family} | {dual} | {len(hits)} | {len(hits-old)} | {len(old-hits)} | {false} |')
    lines += ['', '## Every full V2 loss and control error', '',
              'The table includes all missed V1 recoveries and all control calls by either method, including the width replays. Gains compare the same A+B prediction against two benchmarks on exposure C.', '',
              '| Field | Mode | Group | V1 call | V2 call | V1 reference | C vs single | C vs fixed |',
              '|---|---|---|---:|---:|---|---:|---:|']
    before = len(lines)
    with (folder/'summary.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            if (r['group'] in stats.CONTROL and int(r['v1_call'])+int(r['v2_call'])) or int(r['v1_hit'])>int(r['v2_hit']):
                lines.append('| '+' | '.join([r[x] for x in ('id','mode','group','v1_call','v2_call','v1_null')]+
                                             [f"{float(r[x]):.2f}" for x in ('c_single','c_fixed')])+' |')
    if before == len(lines):
        lines = lines[:before-4] + ['No V1 recovery losses or confirmed control calls by either version.']
    (folder/'RULES.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder
    print(verify(folder), 'records verified')
    effects(folder)

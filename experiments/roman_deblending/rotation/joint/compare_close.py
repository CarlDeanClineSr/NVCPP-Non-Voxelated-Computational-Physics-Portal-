"""Post-hoc E-only comparisons on the existing fine 4 px bilinear replays."""
import copy
import csv
import gzip
import json
import lzma
import sys
from pathlib import Path
from zipfile import ZipFile

import fine_v24 as fine
from fine_v24 import p, cal, v
import numpy as np

HERE = Path(__file__).resolve().parent
GATES = ('drop', 'track', 'swap')


def gains(fit, obs, shift, q, n):
    """Use fitted quantities only. Do not optimize any parameters against E."""
    m = fit['template']
    pred = p.prediction(fit, m, shift, -90, q)

    def score(null):
        var = 100 + n*n + np.maximum(null - 1000, 0)
        return np.sum(((obs-null)**2 - (obs-pred)**2)/var)

    tmp = copy.deepcopy(fit)
    z = tmp['fits'][m]['p']
    peak = z[-1]
    z[-1] = 0.
    drop = p.prediction(tmp, m, shift, -90, q)
    # Undisplaced detector-track ghost, original ABC optics and peak, no jitter.
    xy = np.array(z[5:7]) + v.rot(-90) @ z[7:9] - np.rint(shift)
    track = drop + v.old.model(np.r_[0, z[1:4], peak, xy], beta=fit['beta'])
    # The fixed hypothesis has an exchange symmetry at zero displacement.
    # Test both choices of which component moves when the detector shifts.
    u = tmp['fits']['fixed']['p']
    u[4], u[9] = u[9], u[4]
    u[5:7] = (np.array(u[5:7]) + u[7:9]).tolist()
    u[7:9] = (-np.array(u[7:9])).tolist()
    swap = p.prediction(tmp, 'fixed', shift, -90, q)
    return dict(drop=score(drop), track=score(track), swap=score(swap))


def aperture(fit, obs, shift, q, n):
    # Descriptive diagnostic only. This term never changes the decision.
    name = fit['template']
    pt = np.array(fit['fits'][name]['p'])
    xy = pt[5:7]+shift-np.rint(shift)+v.rot(-90)@pt[7:9]
    pred = p.prediction(fit,name,shift,-90,q)
    base = p.prediction(fit,'single',shift,-90,q)
    var = 100+n*n+np.maximum(base-1000,0)
    gain = ((obs-base)**2-(obs-pred)**2)/var
    return gain[np.hypot(v.old.X-xy[0],v.old.Y-xy[1])<=1.5].sum()


def replay(base):
    with lzma.open(base/'decisions.csv.xz', 'rt') as stream:
        src = {(int(r['id']), r['kind'], r['direction']): r for r in csv.DictReader(stream)
               if r['method']=='bilinear' and float(r['distance'])==4}
    assert len(src) == 4608
    with ZipFile(base/'fits.zip') as fits:
        for i in range(fine.N):
            raw = fits.read(f'{i:03}.abc')
            info, truth, _ = fine.scene(i, fine.kinds(i)[0])
            n = info['noise']
            stars = cal.stars(info['seed'], n, truth)
            grid = [(name, s, cal.estimate(stars,'bilinear',s)['q'])
                    for d,name,s in fine.SHIFTS if d == 4]
            for kind, case in json.loads(gzip.decompress(raw)).items():
                fit = case['fit']
                fixed = fit['fits']['fixed']['p']
                _, _, frame = fine.scene(i,kind)
                D = frame(3)
                d = v.old.assess(fit,D,90,n)
                for name, s, q in grid:
                    r = src[i,kind,name]
                    E = frame(4,s)
                    assert p.digest(raw)==r['sha']
                    assert p.digest(D.tobytes())==r['D_hash'] and p.digest(E.tobytes())==r['E_hash']
                    e = p.confirm_E(fit,E,s,q,n)
                    for tag, pair in [('D',d),('E',e)]:
                        for model in ('single','fixed'):
                            x = r[tag+'_'+model]
                            assert (not x and model not in pair) or np.isclose(
                                float(x),pair[model],rtol=1e-10,atol=1e-8)
                    call = p.evaluate_decision(d,e)
                    assert call == int(r['call'])
                    event = int(r['call'] if kind in fine.CONTROLS else r['hit'])
                    extra = gains(fit,E,s,q,n) if fit['proposed'] else dict.fromkeys(GATES)
                    yield dict(id=i,kind=kind,gap=info['gap'],direction=name,template=fit['template'],
                               fixed_brighter=int(fixed[9]>fixed[4]),call=int(call),event=event,
                               single=e.get('single'),fixed=e.get('fixed'),
                               central=aperture(fit,E,s,q,n) if fit['proposed'] else None,**extra)


def summarize(rows):
    lines = ['# Exploratory E-only comparisons at 4 px with bilinear calibration','',
             'Hits for positive scenes and calls for controls. Each added check requires '
             'weighted residual improvement above 10 on top of both existing E checks and D. '
             'The eight views of each field are correlated. Parentheses give distinct fields '
             'with at least one event. All changes are losses by construction.','',
             '- Drop removes just the sky component of the winning template.',
             '- Track replaces that component with its unshifted detector prediction at the E roll, '
             'using the fitted central optics. No injected positions enter either score.',
             '- Swap tests the other labeling of the fixed model, exchanging the primary and '
             'secondary before applying the displacement. Only one component translates.','',
             '| Group | Views | Baseline | Drop | Track | Both | Swap |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for label, kinds in [('Positive', ('sky','mixed'))] + [
            (k,(k,)) for k in ('sky','mixed','stress',*fine.CONTROLS)]:
        data = [r for r in rows if r['kind'] in kinds]
        cols = []
        for tests in [(),('drop',),('track',),('drop','track'),('swap',)]:
            kept = [r['id'] for r in data if r['event'] and all(r[t]>10 for t in tests)]
            cols.append(f'{len(kept)} ({len(set(kept))})')
        lines.append(f'| {label} | {len(data)} | ' + ' | '.join(cols) + ' |')
    lines += ['', '## Recovery cost of the track check', '',
              'The track alternative closely resembles one simulated artifact family. '
              'This is a post-hoc test on the original fields. A fresh challenge is needed.', '',
              '| Direction | Baseline hits | Track hits | Lost field IDs |',
              '|---|---:|---:|---|']
    for direction in fine.det.DIRECTIONS:
        hits = [r for r in rows if r['kind'] in ('sky','mixed') and
                r['direction']==direction and r['event']]
        lost = [str(r['id']) for r in hits if r['track']<=10]
        lines.append(f"| {direction} | {len(hits)} | {len(hits)-len(lost)} | {', '.join(lost)} |")
    lines += ['', 'Each direction needs 85 of 108 hits to reach 78%. '
              'The west direction falls below that mark with the extra track comparison.', '',
              '## Original near-aligned false calls', '',
              'A brighter fixed secondary is a sign of a potential label inversion. '
              'The labeled amplitudes alone cannot establish which component is the primary. '
              'Scores below use each alternative’s own V2.4 variance weights.', '',
              '| Field | Direction | Fixed brighter | Single | Fixed | Drop | Track | Swap |',
              '|---|---|---|---:|---:|---:|---:|---:|']
    for r in rows:
        if r['kind']=='aligned' and r['event']:
            cols = ' | '.join(f'{r[k]:.2f}' for k in ('single','fixed',*GATES))
            lines.append(f"| {r['id']} | {r['direction']} | {r['fixed_brighter']} | {cols} |")
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    out = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'close_checks'
    out.mkdir(exist_ok=True)
    rows = list(replay(HERE/'fine_evidence'))
    assert len(rows)==4608
    with (out/'paired.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (out/'paired.md').write_text(summarize(rows),encoding='utf-8')

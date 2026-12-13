"""Selected-error investigation. Only V2.4 disposable fine-run controls are inputs."""
import fine_v24 as f
from fine_v24 import p, cal, v, det
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import csv
import gzip
import json
import lzma
from zipfile import ZipFile

import numpy as np

BASE = Path(__file__).resolve().parent / 'fine_evidence'
GAPS = (2., 2.5, 3., 3.5, 4.)
REPEATS = 512


def selected():
    # Check raw bytes against the manifest that predates this analysis.
    digests = {name: sha for sha, name in
               (r.split() for r in (BASE / 'SHA256SUMS').read_text().splitlines())}
    raw = lzma.open(BASE / 'decisions.csv.xz').read()
    assert p.digest(raw) == digests['decisions.csv']
    group = {}
    for r in csv.DictReader(raw.decode().splitlines()):
        if (r['kind'], r['method'], float(r['distance'])) == ('aligned', 'bilinear', 4.):
            assert r['direction'] not in group.setdefault(int(r['id']), {})
            group[int(r['id'])][r['direction']] = r
    assert set(group) == set(range(108,216))
    assert all(set(d) == set(det.DIRECTIONS) for d in group.values())
    result = {}
    with ZipFile(BASE / 'fits.zip') as z:
        for i, views in sorted(group.items()):
            if not any(int(x['call']) for x in views.values()):
                continue
            data = z.read(f'{i:03}.abc')
            assert p.digest(data) == digests[f'{i:03}.abc']
            assert all(row['sha'] == p.digest(data) for row in views.values())
            result[i] = (views, json.loads(gzip.decompress(data))['aligned'])
    assert len(result) == 12 and sum(int(r['call']) for d,_ in result.values()
                                    for r in d.values()) == 19
    return result


def render(info, truth, gap, k, delta=p.ZERO, flat=False, noise_seed=None):
    """Replicate fine_v24 'aligned' with only the apparent gap overridden."""
    seed = info['seed']
    rng = np.random.default_rng(seed)
    center = rng.uniform(-.4, .4, 2)
    offset = v.rot(rng.uniform(0, 360)) @ [gap, 0]
    width = rng.uniform(2.7, 3.8)
    roll = (0, info['angle'], -30, 90, -90)[k]
    primary, sky, _, _ = det.positions(center, offset, delta, roll, width)
    ghost = sky.copy()
    if k >= 2:
        r = np.random.default_rng([seed, 300+k])
        ghost = sky-delta + v.rot(r.uniform(0,360)) @ [.3,0]
    signal = info['flux'] * det.profile(primary, truth(p.ZERO if flat else delta))
    other = info['flux']/info['ratio'] * det.profile(ghost, truth(p.ZERO))
    g = np.random.default_rng([seed if noise_seed is None else noise_seed,1+k])
    obs = det.crop(g.poisson(100+(signal+other))+g.normal(900,info['noise'],signal.shape), delta)
    return obs, det.crop(signal,delta), det.crop(other,delta), primary, sky, ghost


def fit_abc(frames, info, init_q, q):
    A, B, C = frames
    a, n = info['angle'], info['noise']
    ab = v.decide(v.old.fit_ab(A,B,a,n,init_q[:3],init_q[3]),a,init_q[3])
    abc = v.abc(A,B,C,a,n,q,ab)
    return dict(ab=ab, abc=abc)


def assess(fit, d, E, delta, q, noise):
    gains = p.confirm_E(fit,E,delta,q,noise)
    return int(p.evaluate_decision(d,gains)), gains


def gain_components(fit, d, E, delta, q, n, primary, ghost, seed):
    """The E gain is affine in the pixels. Keep the D and ABC gates frozen."""
    pred = p.prediction(fit,fit['template'],delta,-90,q)
    out = {}
    terms = []
    for m in ('single','fixed'):
        null = p.prediction(fit,m,delta,-90,q)
        w = (pred-null)/(100+n*n+np.maximum(null-1000,0))
        base = (w*(2*(1000+primary)-pred-null)).sum()
        extra = (2*w*ghost).sum()
        err = (2*w*(E-1000-primary-ghost)).sum()
        out.update({m+'_primary':base,m+'_ghost':extra,m+'_noise':err})
        terms.append((w,base,extra))
    pass_d = int(fit['proposed'] and min(d.values())>10)
    out['mean_pass'] = int(pass_d and min(b+e for w,b,e in terms)>10)
    out['mean_no_ghost'] = int(pass_d and min(b for w,b,e in terms)>10)
    # Independent conditional E pixels with the same Poisson + Gaussian law.
    # Independent Poisson superposition permits a paired ghost-removal test.
    counts = [0,0]
    if pass_d:
        rng = np.random.default_rng(seed)
        for j in range(0,REPEATS,64):
            size = (64,)+E.shape
            noise = rng.poisson(100+primary,size)-100-primary+rng.normal(0,n,size)
            added = rng.poisson(ghost,size)
            for k, deviation in enumerate((noise, noise+added)):
                gains = [b + (deviation*(2*w)).sum(axis=(1,2)) for w,b,e in terms]
                counts[k] += int(np.sum(np.minimum(*gains)>10))
    out.update(no_ghost_hits=counts[0], repeat_hits=counts[1], trials=REPEATS)
    return out


def one(job):
    i, (original, archived), folder = job
    info, truth, ref = f.scene(i, 'aligned')
    n = info['noise']
    center = truth(p.ZERO)
    stars = cal.stars(info['seed'], n, truth)
    med = np.median([s['q'] for s in stars],axis=0)
    local = cal.estimate(stars,'local',p.ZERO)['q']
    grid = {dr: cal.estimate(stars,'bilinear',det.shift(4,dr)) for dr in det.DIRECTIONS}
    sealed = {'info':info,'stars':stars,'grid':grid,'fits':{}}
    rows = []
    for gap in sorted(set(GAPS) | {float(info['gap'])}):
        frames = [render(info,truth,gap,k)[0] for k in range(3)]
        raw_hash = p.digest(np.stack(frames).tobytes())
        path = folder / f'{i}_{int(gap*10)}.fit'
        fits = dict(abc_hash=raw_hash, gap=gap,
                    measured=fit_abc(frames,info,med,local),
                    oracle=fit_abc(frames,info,center,center))
        sha = p.freeze_parameters(path,fits)
        fits = p.read(path,sha)
        sealed['fits'][str(gap)] = sha
        fit, ideal = (fits[k]['abc'] for k in ('measured','oracle'))
        if gap == info['gap']:
            assert raw_hash == archived['abc_hash'] and fit == archived['fit']
        D = render(info,truth,gap,3)[0]
        d = v.old.assess(fit,D,90,n)
        d0 = v.old.assess(ideal,D,90,n)
        pt = np.array(fit['fits'][fit['template']]['p'])
        fixed = fit['fits']['fixed']['p']
        single = fit['fits']['single']['p']
        for j, dr in enumerate(det.DIRECTIONS):
            delta = det.shift(4,dr)
            E, primary, ghost, loc, sky, pos = render(info,truth,gap,4,delta)
            flat, fp, fg, *_ = render(info,truth,gap,4,delta,True)
            est = grid[dr]
            q = est['q']
            actual = truth(delta)
            call, gains = assess(fit,d,E,delta,q,n)
            if gap == info['gap']:
                r = original[dr]
                assert np.array_equal(E,ref(4,delta))
                assert p.digest(E.tobytes()) == r['E_hash'] and p.digest(D.tobytes()) == r['D_hash']
                assert call == int(r['call'])
                for m in ('single','fixed'):
                    assert d[m] == float(r['D_'+m]) and gains[m] == float(r['E_'+m])
            parts = gain_components(fit,d,E,delta,q,n,primary,ghost,[137250000,i,int(gap*10),j])
            for key,value in gains.items():
                assert np.isclose(value,sum(parts[key+'_'+k] for k in ('primary','ghost','noise')),atol=1e-8)
            x = pt[5:7] + delta + v.rot(-90) @ pt[7:9]
            width,ell,angle,beta = cal.optics(actual)
            # Evaluate local Moffat gradient at the predicted secondary in electrons/pixel.
            a,b,h,t = actual
            dx,dy = x-loc
            u,w = a*dx+h*dy,b*dy
            peak = primary.max() # correct to the continuous central peak
            yy,xx = np.unravel_index(primary.argmax(),primary.shape)
            gx,gy = [xx-13,yy-13] + np.rint(delta)-loc
            peak *= (1+(a*gx+h*gy)**2+(b*gy)**2)**t
            grad = 2*t*peak*np.hypot(a*u,h*u+b*w)/(1+u*u+w*w)**(t+1)
            row = dict(id=i, original_gap=info['gap'],gap=gap,original=int(gap==info['gap']),
                       sweep=int(gap in GAPS), direction=dr, angle=info['angle'],ratio=info['ratio'],
                       flux=info['flux'],artifact_flux=info['flux']/info['ratio'],noise=n,
                       beta=info['beta'], fit_sha=sha, E_sha=p.digest(E.tobytes()),
                       proposed=int(fit['proposed']),template=fit['template'],
                       D_single=d.get('single'),D_fixed=d.get('fixed'),
                       D_pass=int(bool(d) and min(d.values())>10), E_single=gains.get('single'),
                       E_fixed=gains.get('fixed'),call=call,
                       E_true_psf=assess(fit,d,E,delta,actual,n)[0],
                       all_true_psf=assess(ideal,d0,E,delta,actual,n)[0],
                       flat_true_psf=assess(ideal,d0,flat,delta,center,n)[0],
                       ideal_mean=assess(ideal,d0,1000+primary+ghost,delta,actual,n)[0],
                       flat_ideal_mean=assess(ideal,d0,1000+fp+fg,delta,center,n)[0],
                       ghost_to_primary=np.linalg.norm(pos-loc),ghost_to_sky=np.linalg.norm(pos-sky),
                       ghost_to_fit=np.linalg.norm(pos-x),fit_error=np.linalg.norm(x-sky),
                       psf_cosine=(primary*ghost).sum()/np.linalg.norm(primary)/np.linalg.norm(ghost),
                       primary_gradient=grad,primary_centroid_bias=np.linalg.norm(single[5:7]-info['center']),
                       fixed_inverted=int(fixed[9]>fixed[4]),fwhm=width,
                       width_error=est['optics'][0]/width-1,ell_error=est['optics'][1]-ell,
                       theta_error=(est['optics'][2]-angle+90)%180-90,beta_error=est['optics'][3]-beta,
                       **parts)
            rows.append(row)
    p.freeze_parameters(folder / f'{i}.cal',sealed)
    return rows


def run(folder, workers):
    if not __debug__:
        raise ValueError('enable integrity assertions')
    inputs = selected()
    folder.mkdir()
    with ProcessPoolExecutor(workers) as pool:
        rows = [r for group in pool.map(one,[(i,item,folder) for i,item in inputs.items()]) for r in group]
    assert len(rows)==496 and sum(r['sweep'] for r in rows)==480
    assert sum(r['original']*r['call'] for r in rows)==19
    with (folder/'views.csv').open('w',newline='') as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('checked 96 original views, 480 sweep views, 496 unique records')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    run(args.folder,args.workers)

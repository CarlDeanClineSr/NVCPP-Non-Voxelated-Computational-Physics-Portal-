"""Paired regional V2.4 development sweep, restricted to 252 in-code seeds."""
import joint_v24 as p
from joint_v24 import cal, det, v
import argparse
import csv
import gzip
import json
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy

N=252
DISTANCES=tuple(j/4 for j in range(8,17))
METHODS=('local','bilinear')
CONTROLS=('aligned','independent','persistent','mismatch')
SHIFTS=tuple((d,name,v.rot(45*j) @ [d,0.]) for d in DISTANCES
             for j,name in enumerate(det.DIRECTIONS))


def kinds(i):
    if i not in range(N):
        raise ValueError('fresh development IDs only')
    if i<108:
        return (('sky','mixed')[i.bit_count()%2],)
    return CONTROLS if i<216 else ('stress',)


def scene(i,kind):
    if kind not in kinds(i):
        raise ValueError('unexpected scene variant')
    regional=True
    seed=137240000+i
    gap,angle,ratio,beta,flux,n=v.GRID[i%108]
    if kind=='stress':
        gap,angle,ratio,beta,n=3,10,12,1.9,12
    rng=np.random.default_rng(seed)
    center=rng.uniform(-.4,.4,2)
    offset=v.rot(rng.uniform(0,360))@[gap,0]
    width=rng.uniform(2.7,3.8)
    axis=rng.uniform(.67,.82) if kind=='stress' else rng.uniform(.8,.97)
    theta=rng.uniform(0,180)
    info=dict(id=i,seed=seed,kind=kind,regional=int(regional),angle=angle,
              gap=gap,ratio=ratio,noise=n,flux=flux,beta=beta,center=center,offset=offset)
    def truth(site):
        x,y=np.asarray(site)/16*(int(regional)*(1.45 if kind=='stress' else 1))
        b=beta+.26*x-.13*y
        R=v.rot(-theta-18*y)
        widths=width*np.array([1+.08*x,axis*(1-.05*y)])
        T=np.linalg.cholesky(R.T@np.diag(4*(2**(1/b)-1)/widths**2)@R).T
        return np.array([T[0,0],T[1,1],T[0,1],b])
    def frame(k,delta=p.ZERO):
        roll=(0,angle,-30,90,-90)[k]
        g=np.random.default_rng([seed,1+k])
        primary,sky,fixed,_=det.positions(center,offset,delta,roll,width)
        signal=flux*det.profile(primary,truth(delta))
        if kind in ('sky','mixed','stress','mimic') or (kind not in ('single','persistent') and k<2):
            signal+=flux/ratio*det.profile(sky,truth(delta))
        if kind in ('mixed','persistent'):
            signal+=flux/ratio*det.profile(fixed,truth(p.ZERO))
        if k>=2 and kind in ('independent','aligned','mismatch'):
            pos=sky-delta
            q=truth(p.ZERO)
            r=np.random.default_rng([seed,300+k])
            if kind=='aligned':
                pos=pos+v.rot(r.uniform(0,360))@[.3,0]
            if kind=='independent':
                pos=center+v.rot(r.uniform(0,360))@[r.uniform(2,9),0]
            if kind=='mismatch':
                q[:3]/=1.2
            signal+=flux/ratio*det.profile(pos,q)
        return det.crop(g.poisson(100+signal)+g.normal(900,n,signal.shape),delta)
    return info,truth,frame


def generate(folder,i):
    info,truth,_=scene(i,kinds(i)[0])
    n,a=info['noise'],info['angle']
    stars=cal.stars(info['seed'],n,truth)
    median=np.median([s['q'] for s in stars],axis=0)
    q=cal.estimate(stars,'local',p.ZERO)['q']
    if not np.array_equal(q,cal.estimate(stars,'bilinear',p.ZERO)['q']):
        raise ValueError('center method mismatch')
    grid=[]
    for dist,name,delta in SHIFTS:
        grid.append(dict(distance=dist,direction=name,shift=delta,truth=truth(delta),
                         **{m:cal.estimate(stars,m,delta) for m in METHODS}))
    prefix=folder/f'{i:03}'
    p.freeze_parameters(prefix.with_suffix('.cal'),dict(stars=stars,grid=grid))
    # Three of the four control variants share the same A+B pixels.
    starts={}
    cases={}
    for kind in kinds(i):
        meta,_,frame=scene(i,kind)
        A,B=frame(0),frame(1)
        key=p.digest(np.stack([A,B]).tobytes())
        if key not in starts:
            starts[key]=v.decide(v.old.fit_ab(A,B,a,n,median[:3],median[3]),a,median[3])
        cases[kind]=dict(info=meta,initial=key)
    p.freeze_parameters(prefix.with_suffix('.ab'),starts)
    for kind,case in cases.items():
        _,_,frame=scene(i,kind)
        A,B,C=map(frame,range(3))
        case['abc_hash']=p.digest(np.stack([A,B,C]).tobytes())
        case['fit']=v.abc(A,B,C,a,n,q,starts[case['initial']])
    sha=p.freeze_parameters(prefix.with_suffix('.abc'),cases)
    frozen=p.read(prefix.with_suffix('.abc'),sha)
    rows=[]
    for kind,case in frozen.items():
        meta=case['info']
        _,_,frame=scene(i,kind)
        fit=case['fit']
        D=frame(3)
        d=v.old.assess(fit,D,90,n)
        pt=np.array(fit['fits'][fit['template']]['p'])
        error=np.linalg.norm(pt[5:7]+pt[7:9]-np.add(meta['center'],meta['offset']))
        common=dict(id=i,kind=kind,seed=info['seed'],angle=a,noise=n,gap=meta['gap'],
                    ratio=meta['ratio'],beta=meta['beta'],flux=meta['flux'],sha=sha,
                    proposed=int(fit['proposed']),D_hash=p.digest(D.tobytes()),
                    D_single=d.get('single'),D_fixed=d.get('fixed'),error=error)
        for site in grid:
            delta=site['shift']
            E=frame(4,delta)
            ehash=p.digest(E.tobytes())
            actual=cal.optics(site['truth'])
            dist=site['distance']
            for method in METHODS:
                est=site[method]
                e=p.confirm_E(fit,E,delta,est['q'],n)
                call=p.evaluate_decision(d,e)
                hit=call and error<=1 and kind not in CONTROLS
                diff=est['optics']-actual
                diff[0]/=actual[0]
                diff[2]=(diff[2]+90)%180-90
                row=dict(common,method=method,distance=dist,direction=site['direction'],
                         Q=dist/est['optics'][0],true_Q=dist/actual[0],E_hash=ehash,
                         E_single=e.get('single'),E_fixed=e.get('fixed'),call=int(call),hit=int(hit))
                for k,label in enumerate(('width','ellipticity','orientation','wing')):
                    row[label]=diff[k]
                    row[label+'_sd']=est['sd'][k]
                rows.append(row)
    p.freeze_parameters(prefix.with_suffix('.log'),rows)


def worker(job):
    generate(*job)


def run(folder,workers):
    folder.mkdir()
    with ProcessPoolExecutor(workers) as pool:
        list(pool.map(worker,((folder,i) for i in range(N))))
    with (folder/'decisions.csv').open('w',newline='') as f:
        for i in range(N):
            rows=json.loads(gzip.decompress((folder/f'{i:03}.log').read_bytes()))
            if not i:
                writer=csv.DictWriter(f,fieldnames=sorted(rows[0]),lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
    print('completed',folder,platform.python_version(),np.__version__,scipy.__version__)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    run(args.folder,args.workers)

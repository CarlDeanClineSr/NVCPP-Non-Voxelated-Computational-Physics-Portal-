"""Frozen V2.5 development challenge. Reuse V2.4 fits and confirmation."""
import fine_v24 as old
from fine_v24 import p, cal, det, v, np, N, kinds, csv, Path, argparse, ProcessPoolExecutor
from compare_close import gains, aperture
import gzip
import json

RULES = ('base','L','S','T','LS','LT','ST','LST')
SEED = 150250000


def decisions(base, local, swapped, track):
    checks = dict(L=np.isfinite(local) and local>0,
                  S=np.isfinite(swapped) and swapped>10,
                  T=np.isfinite(track) and track>10)
    return {key:int(base and (key=='base' or all(checks[c] for c in key))) for key in RULES}


def confirm(fit, d, obs, shift, q, noise):
    e = p.confirm_E(fit,obs,shift,q,noise)
    base = p.evaluate_decision(d,e)
    scores = (np.nan,)*3
    if fit['proposed']:
        alt = gains(fit,obs,shift,q,noise)
        scores = aperture(fit,obs,shift,q,noise), alt['swap'], alt['track']
    return dict(E_single=e.get('single'), E_fixed=e.get('fixed'),
                local=scores[0], swapped=scores[1], track=scores[2],
                **decisions(base,*scores))


# Versioned fine simulator with a new seed block and optional E-only motion.
def scene(i,kind):
    if kind not in kinds(i):
        raise ValueError('unexpected scene variant')
    regional=True
    seed=SEED+i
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
    def frame(k,delta=p.ZERO,fraction=0.):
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
            if fraction:
                if k!=4 or kind!="aligned" or fraction not in (.25,.5,.75,1.):
                    raise ValueError("bad motion variant")
                pos=pos+fraction*delta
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


def one(job):
    folder,i=job
    meta,truth,_=scene(i,kinds(i)[0])
    a,n=meta['angle'],meta['noise']
    stars=cal.stars(meta['seed'],n,truth)
    med=np.median([s['q'] for s in stars],axis=0)
    q=cal.estimate(stars,'local',p.ZERO)['q']
    grid={dr:cal.estimate(stars,'bilinear',det.shift(4,dr)) for dr in det.DIRECTIONS}
    starts, cases = {}, {}
    for kind in kinds(i):
        _,_,frame=scene(i,kind)
        A,B,C=map(frame,range(3))
        key=p.digest(np.stack([A,B]).tobytes())
        if key not in starts:
            starts[key]=v.decide(v.old.fit_ab(A,B,a,n,med[:3],med[3]),a,med[3])
        cases[kind]=dict(start=key, pixels=p.digest(np.stack([A,B,C]).tobytes()),
                         fit=v.abc(A,B,C,a,n,q,starts[key]))
    path=folder/f'{i:03}.fit'
    sha=p.freeze_parameters(path,dict(meta=meta,stars=stars,grid=grid,starts=starts,cases=cases))
    locked=p.read(path,sha)
    rows=[]
    for kind,case in locked['cases'].items():
        _,_,frame=scene(i,kind)
        fit=case['fit']
        D=frame(3)
        d=v.old.assess(fit,D,90,n)
        z=np.array(fit['fits'][fit['template']]['p'])
        error=np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset'])
        for dr in det.DIRECTIONS:
            shift=det.shift(4,dr)
            for frac in ((0,.25,.5,.75,1.) if kind=='aligned' else (0,)):
                E=frame(4,shift,frac)
                scores=confirm(fit,d,E,shift,np.array(locked['grid'][dr]['q']),n)
                label=f'motion{int(frac*100)}' if frac else kind
                rows.append(dict(id=i,seed=meta['seed'],kind=label,direction=dr,
                                 gap=meta['gap'],ratio=meta['ratio'],angle=a,noise=n,
                                 sha=sha,D_hash=p.digest(D.tobytes()),E_hash=p.digest(E.tobytes()),
                                 proposed=int(fit['proposed']),template=fit['template'],error=error,
                                 D_single=d.get('single'),D_fixed=d.get('fixed'),**scores))
    return rows


def run(folder,workers):
    folder.mkdir()
    with ProcessPoolExecutor(workers) as pool, (folder/'views.csv').open('w',newline='') as out:
        for i,rows in enumerate(pool.map(one,[(folder,i) for i in range(N)])):
            if i==0:
                w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
                w.writeheader()
            w.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    run(args.folder,args.workers)

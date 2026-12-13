"""Five-exposure development pilot. Only 36 built-in field IDs."""
import joint_v23 as v
import calibration_v24 as cal
import displacement_v24 as det
import numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv,json,gzip,sys,hashlib

ZERO=np.zeros(2)
PILOT=(0,2,8)
digest=v.digest


def pack(obj):
    return gzip.compress(json.dumps(obj,sort_keys=True,allow_nan=False,
                         default=lambda x:x.tolist()).encode(),compresslevel=3,mtime=0)


def freeze_parameters(path,data):
    raw=pack(data)
    v.write(path,raw)
    return digest(raw)


def read(path,sha):
    raw=path.read_bytes()
    if digest(raw)!=sha:
        raise ValueError('changed seal')
    return json.loads(gzip.decompress(raw))


def scene(i,regional):
    if i not in range(36):
        raise ValueError('disposable pilot IDs only')
    seed=115240000+i
    j=i%12
    group=('positive','control','stress')[i//12]
    kind=('sky','mixed')[j%2] if group!='control' else ('single','fixed','vanished')[j%3]
    angle=(10,20,40)[j%3]
    gap=(3,5,8)[(j//2)%3]
    ratio=(3,8,12)[(j//3)%3]
    n=12 if group=='stress' or j%4==0 else 6
    rng=np.random.default_rng(seed)
    center=rng.uniform(-.4,.4,2)
    offset=v.rot(rng.uniform(0,360))@[gap,0]
    flux=(4000,8000)[j%2]
    beta=(1.9,2.4,3.,3.6)[j%4]
    width=rng.uniform(2.7,3.8)
    axis=rng.uniform(.67,.82) if group=='stress' else rng.uniform(.8,.97)
    theta=rng.uniform(0,180)
    info=dict(id=i,seed=seed,group=group,kind=kind,regional=int(regional),angle=angle,
              gap=gap,ratio=ratio,noise=n,flux=flux,beta=beta,center=center,offset=offset)
    def truth(site):
        x,y=np.asarray(site)/16*(int(regional)*(1.45 if group=='stress' else 1))
        b=beta+.26*x-.13*y
        R=v.rot(-theta-18*y)
        widths=width*np.array([1+.08*x,axis*(1-.05*y)])
        T=np.linalg.cholesky(R.T@np.diag(4*(2**(1/b)-1)/widths**2)@R).T
        return np.array([T[0,0],T[1,1],T[0,1],b])
    def frame(k,delta=ZERO):
        roll=(0,angle,-30,90,-90)[k]
        rng=np.random.default_rng([seed,1+k])
        p,s,f,_=det.positions(center,offset,delta,roll,width)
        signal=flux*det.profile(p,truth(delta))
        if kind in ('sky','mixed') or (kind=='vanished' and k<3):
            signal+=flux/ratio*det.profile(s,truth(delta))
        if kind in ('mixed','fixed'):
            signal+=flux/ratio*det.profile(f,truth(ZERO))
        return det.crop(rng.poisson(100+signal)+rng.normal(900,n,signal.shape),delta)
    return info,truth,frame


def fit_ABC(frames,a,n,q):
    initial=v.old.fit_ab(*frames[:2],a,n,q[:3],q[3])
    fit=v.abc(*frames,a,n,q,initial)
    sd=np.sqrt(100+n*n+np.maximum(np.stack(frames)-1000,0))
    for m,f in fit['fits'].items():
        p=np.array(f['p'])
        def residual(x):
            return (np.stack([v.image(x,m,t,beta=q[3]) for t in (0,a,-30)])-frames)/sd
        f['residuals']=residual(p)
        # Conditional log likelihood along x offset (primary x for single).
        def shifted(d):
            x=p.copy()
            x[5 if m=='single' else 7]+=d
            return -.5*np.sum(residual(x)**2)
        f['slice']=[shifted(d) for d in (-1,-.5,0,.5,1)]
    return fit


def prediction(fit,m,delta,roll,q):
    p=np.array(fit['fits'][m]['p'])
    center=p[5:7]
    origin=np.rint(delta)
    p0,s,f,_=det.positions(center,p[7:9] if m!='single' else ZERO,delta,roll,1)
    # Frozen peak amplitudes converted to equal integrated flux on the new PSF.
    scale=(q[0]*q[1]*(q[3]-1))/(p[1]*p[2]*(fit['beta']-1))
    im=v.old.model(np.r_[p[0],q[:3],p[4]*scale,p0-origin],beta=q[3])
    if m in ('sky','mixed'):
        im+=v.old.model(np.r_[0,q[:3],p[-1]*scale,s-origin],beta=q[3])
    if m in ('fixed','mixed'):
        im+=v.old.model(np.r_[0,p[1:4],p[9],f-origin],beta=fit['beta'])
    return im


def confirm(fit,obs,delta,roll,q,n):
    if obs.shape!=(27,27) or not np.isfinite(obs).all():
        raise ValueError('invalid confirmation')
    if not fit['proposed']:
        return {}
    pred=prediction(fit,fit['template'],delta,roll,q)
    gains={}
    for m in ('single','fixed'):
        null=prediction(fit,m,delta,roll,q)
        gains[m]=float(np.sum(((obs-null)**2-(obs-pred)**2)/(100+n*n+np.maximum(null-1000,0))))
    return gains


def confirm_D(fit,obs,q,n):
    return confirm(fit,obs,ZERO,90,q,n)


def confirm_E(fit,obs,delta,q,n):
    return confirm(fit,obs,delta,-90,q,n)


def evaluate_decision(d,e):
    return all(set(g)=={'single','fixed'} and all(np.isfinite(x) and x>10 for x in g.values()) for g in (d,e))


def one(job):
    folder,i,regional=job
    info,truth,frame=scene(i,regional)
    direction=det.DIRECTIONS[i%8]
    shifts=[det.shift(d,direction) for d in PILOT]
    abc=np.stack([frame(k) for k in range(3)])
    n=info['noise']
    stars=cal.stars(info['seed'],n,truth)
    data=dict(info=info,abc=abc,stars=stars,shifts=shifts,arms={})
    for method in cal.METHODS:
        estimates=[cal.estimate(stars,method,s) for s in shifts]
        fit=fit_ABC(abc,info['angle'],n,estimates[0]['q'])
        data['arms'][method]=dict(estimates=estimates,fit=fit)
    path=folder/f'{i:02}-{int(regional)}.abc'
    sha=freeze_parameters(path,data)
    sealed=read(path,sha)
    D=frame(3)
    E=[frame(4,s) for s in shifts]
    repeats=digest(pack(dict(D=D,E=E)))
    v.write(path.with_suffix('.de'),pack(dict(D=D,E=E)))
    rows=[]
    for method,arm in sealed['arms'].items():
        f=arm['fit']
        p=np.array(f['fits'][f['template']]['p'])
        err=np.linalg.norm(p[5:7]+p[7:9]-info['center']-info['offset'])
        d=confirm_D(f,D,arm['estimates'][0]['q'],n)
        for k,s in enumerate(shifts):
            est=arm['estimates'][k]
            e=confirm_E(f,E[k],s,est['q'],n)
            call=evaluate_decision(d,e)
            primary,sky,fixed,Q=det.positions(p[5:7],p[7:9],s,-90,est['optics'][0])
            rows.append(dict(id=i,group=info['group'],kind=info['kind'],regional=int(regional),
                method=method,sha=sha,repeats=repeats,direction=direction,distance=PILOT[k],
                dx=s[0],dy=s[1],Q=Q,primary_x=primary[0],primary_y=primary[1],
                sky_x=sky[0],sky_y=sky[1],fixed_x=fixed[0],fixed_y=fixed[1],
                width_error=est['optics'][0]/cal.optics(truth(s))[0]-1,
                failed=sum(not x['ok'] for x in f['fits'].values()),pre=int(f['proposed']),
                D_single=d.get('single'),D_fixed=d.get('fixed'),E_single=e.get('single'),E_fixed=e.get('fixed'),
                call=int(call),hit=int(call and err<=1 and info['group']!='control')))
    return rows


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir()
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        rows=[r for group in pool.map(one,((folder,i,b) for i in range(36) for b in (False,True))) for r in group]
    with (folder/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

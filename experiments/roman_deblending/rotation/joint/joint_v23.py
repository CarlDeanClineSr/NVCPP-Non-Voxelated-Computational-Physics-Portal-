"""V2.3 synthetic-only comparison. No validation inputs."""
import joint_v22 as old
from joint_v22 import X,Y,rot,image,GRID,v2,write,encode,digest
import numpy as np
import csv,json,sys
from scipy.optimize import least_squares
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
GROUPS=('sky','mixed','single','fixed','vanished','persistent','independent','drift','aligned','mimic')
N=len(GRID)*len(GROUPS)
def scene(i):
    if not 0 <= i < N:
        raise ValueError('invalid disposable field number')
    block, kind = divmod(i, len(GROUPS))
    gap, angle, ratio, beta, flux, noise = GRID[block]
    group = GROUPS[kind]
    seed = 104200000+i
    rng = np.random.default_rng([seed, 0])
    origin = rng.uniform(-.45, .45, 2)
    offset = rot(rng.uniform(0, 360)) @ [gap, 0.]
    width, axis, theta = rng.uniform(2.6, 4), rng.uniform(.75, 1), rng.uniform(0, 180)
    mix = float(rng.choice([.5, 1., 2.])) if group == 'mixed' else 1.
    transform = rot(-theta)
    widths = np.array([width, width*axis])
    info = dict(id=i, seed=seed, group=group, angle=angle, ratio=ratio, flux=flux,
                gap=gap, beta=beta, noise=noise, major=width, minor=width*axis,
                theta=theta, mix=mix, x=origin[0], y=origin[1],
                dx=offset[0], dy=offset[1])

    def profile(loc):
        scale = widths/(2*np.sqrt(2**(1/beta)-1))
        xy = np.stack([X-loc[0], Y-loc[1]]).reshape(2, -1)
        uv = transform @ xy / scale[:, None]
        psf = (1 + (uv**2).sum(axis=0))**(-beta)
        return psf.reshape(27, 27)/psf.sum()

    def frame(k):
        gen=np.random.default_rng([seed,k+1])
        signal=flux*profile(origin)
        point=origin+rot((0,angle,-30,90)[k])@offset
        if group in ('sky','mixed','mimic') or (k<2 and group in GROUPS[4:]):
            signal+=flux/ratio*profile(point)
        if group in ('mixed','fixed'):
            signal+=mix*flux/ratio*profile(origin+offset)
        if k>=2 and group in ('persistent','independent','drift','aligned'):
            if group=='persistent':
                point=origin+rot(-30)@offset
            elif group=='independent':
                point=origin+rot(gen.uniform(0,360))@np.array([gen.uniform(2,9),0])
            elif group=='drift':
                point=point+rot(gen.uniform(0,360))@np.array([1.5,0])
            elif group=='aligned':
                point=point+rot(gen.uniform(0,360))@np.array([.3,0])
            signal+=flux/ratio*profile(point)
        return gen.poisson(100+signal)+gen.normal(900,noise,(27,27))
    return info,frame


def calibration(info,matched):
    images=[]
    truth=[]
    for j,radius in enumerate((.03,.08,.65,.8,1.)):
        rng=np.random.default_rng([info['seed'],100+j])
        xy=rng.uniform(-.45,.45,2)
        sign=1 if info['beta']==1.9 else -1
        r=0 if matched else radius
        b=info['beta'] if matched or j<2 else ((2.4,3.,3.6) if sign==1 else (1.9,2.4,3.6))[j-2]
        widths=np.array([info['major']*(1+.09*r*sign),info['minor']*(1-.06*r*sign)])
        theta=info['theta']+45*r
        uv=rot(-theta)@np.stack([X-xy[0],Y-xy[1]]).reshape(2,-1)
        shape=(1+((uv/widths[:,None])**2).sum(axis=0)*4*(2**(1/b)-1))**(-b)
        images.append(rng.poisson(100+50000*shape.reshape(27,27)/shape.sum())+rng.normal(900,info['noise'],(27,27)))
        truth.append([radius,*widths,theta,b])
    q,est,sd=old.flexible(images,info['noise'])
    return q,est,truth


def decide(f,a,b):
    s=v2.decide(f,a)['sky']
    return dict(f,beta=b,template=s['model'],proposed=s['status']=='yes')


def abc(A,B,C,a,n,q,initial):
    frames=np.stack([A,B,C])
    angles=(0,a,-30)
    sd=np.sqrt(100+n*n+np.maximum(frames-1000,0))
    fits={}
    for m in old.NAMES:
        p=np.array(initial['fits'][m]['p'])
        p[1:4]=q[:3]
        free=np.r_[0,4:len(p)]
        def full(z):
            y=p.copy()
            y[free]=z
            return y
        def fun(z):
            return ((np.stack([image(full(z),m,t,beta=q[3]) for t in angles])-frames)/sd).ravel()
        def jac(z):
            return np.vstack([image(full(z),m,t,True,q[3])[:,free] for t in angles])/sd.reshape(-1,1)
        lo=np.array([980,0,-12,-12,-11,-11,0,0])[:len(free)]
        hi=np.array([1020,5000,12,12,11,11,5000,5000])[:len(free)]
        sol=least_squares(fun,p[free],jac=jac,bounds=(lo,hi),x_scale='jac',max_nfev=120,ftol=1e-7)
        fits[m]=dict(p=full(sol.x).tolist(),bic=2*sol.cost+len(free)*np.log(frames.size),
                     ok=bool(sol.success),boundary=free[sol.active_mask!=0].tolist(),calls=sol.nfev)
    return decide(dict(fits=fits),a,q[3])


def one(job):
    folder,i=job
    info,frame=scene(i)
    A,B=frame(0),frame(1)
    a,n=info['angle'],info['noise']
    frozen={}
    for mode in ('matched','regional'):
        q,est,truth=calibration(info,mode=='matched')
        ref=decide(old.fit_ab(A,B,a,n,q[:3],q[3]),a,q[3])
        frozen[mode]=dict(ref=ref,stars=est.tolist(),truth=truth)
    path=folder/f'{i:04}.ab'
    write(path,encode(frozen))
    C=frame(2)
    for mode,x in frozen.items():
        est=np.array(x['stars'])
        for key,sub in [('global',est),('local',est[:2])]:
            x[key]=abc(A,B,C,a,n,np.median(sub,axis=0),x['ref'])
    raw=encode(frozen)
    write(path.with_suffix('.abc'),raw)
    D=frame(3)
    rows=[]
    for mode,x in v2._check(path.with_suffix('.abc').read_bytes(),digest(raw)).items():
        row=dict(info,mode=mode,sha=digest(raw),pixels=digest(np.stack([A,B,C,D]).tobytes()))
        for key in ('ref','global','local'):
            f=x[key]
            p=np.array(f['fits'][f['template']]['p'])
            err=np.linalg.norm(p[5:7]+p[7:9]-[info['x']+info['dx'],info['y']+info['dy']])
            passed=f['proposed']
            row[key+'_pre']=int(passed)
            for tag,pix,t in ([('C',C,-30)] if key=='ref' else [])+[('D',D,90)]:
                gains=old.assess(f,pix,t,n)
                for m in v2.NULLS:
                    row[key+'_'+tag+m]=gains.get(m)
                passed=passed and min(gains.values())>10
            row[key+'_call']=int(passed)
            row[key+'_hit']=int(passed and err<=1 and info['group'] in GROUPS[:2])
            row[key+'_error']=err
        rows.append(row)
    return rows


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir()
    with ProcessPoolExecutor(8) as pool:
        rows=[r for batch in pool.map(one,((folder,i) for i in range(N))) for r in batch]
    with (folder/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

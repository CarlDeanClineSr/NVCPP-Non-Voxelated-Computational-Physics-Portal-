"""Synthetic V2.2. Optical model and A+B fit adapted from rotation and joint_fit."""
import joint_v21 as prev
from joint_v21 import v1,v2,write,encode,digest,stars,calibrate
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,json,csv
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter
from scipy.special import softmax
from joint_fit import rot, weights, NAMES
X,Y=v1.ref.X,v1.ref.Y
GROUPS=('sky','mixed','single','fixed','transient_B','transient_C','vanished')
GRID=prev.GRID
N=len(GRID)*len(GROUPS)

def scene(i):
    if not 0 <= i < N:
        raise ValueError('invalid disposable field number')
    block, kind = divmod(i, len(GROUPS))
    gap, angle, ratio, beta, flux, noise = GRID[block]
    group = GROUPS[kind]
    seed = 97200000+i
    rng = np.random.default_rng([seed, 0])
    origin = rng.uniform(-.45, .45, 2)
    offset = v1.rot(rng.uniform(0, 360)) @ [gap, 0.]
    width, axis, theta = rng.uniform(2.6, 4), rng.uniform(.75, 1), rng.uniform(0, 180)
    mix = float(rng.choice([.5, 1., 2.])) if group == 'mixed' else 1.
    transform = v1.rot(-theta)
    widths = np.array([width, width*axis])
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
        if k not in (0, 1, 2, 3):
            raise ValueError('invalid exposure')
        gen = np.random.default_rng([seed, k+1])
        signal = (0 if group == 'blank' else flux)*profile(origin)
        if group in ('sky', 'mixed') or (group == 'vanished' and k < 2):
            signal += flux/ratio*profile(origin+v1.rot((0, angle, -30, 90)[k]) @ offset)
        if group in ('fixed', 'mixed') or group == 'transient_'+'ABCD'[k]:
            signal += mix*flux/ratio*profile(origin+offset)
        return gen.poisson(100+signal)+gen.normal(900, noise, (27, 27))
    return info, frame, profile
def model(p, jac=False, beta=3.):
    # Common elliptical Moffat profile with a triangular coordinate transform.
    bg,a,b,h = p[:4]
    out = np.full(X.shape,bg,dtype=float)
    cols = [np.ones_like(out)]+[np.zeros_like(out) for _ in range(3)]
    for amp,x,y in p[4:].reshape(-1,3):
        dx,dy = X-x,Y-y
        u,v = a*dx+h*dy,b*dy
        r = 1/(1+u*u+v*v)
        out += amp*r**beta
        if jac:
            w = -2*beta*amp*r**(beta+1)
            cols[1] += w*u*dx
            cols[2] += w*v*dy
            cols[3] += w*u*dy
            cols.extend([r**beta,-w*u*a,-w*(u*h+v*b)])
    return np.array(cols).reshape(len(cols),-1).T if jac else out
def image(p, name, angle, jac=False, beta=3.):
    # p = bg, a, b, shear, primary amplitude, x, y, [dx, dy, amplitudes...]
    if name == 'single':
        return model(p, jac, beta)
    parts = ('fixed', 'sky') if name == 'mixed' else (name,)
    transform = np.zeros((7+3*len(parts), len(p)))
    transform[:7,:7] = np.eye(7)
    for i,part in enumerate(parts):
        j = 7+3*i
        transform[j,9+i] = 1
        transform[j+1:j+3,5:7] = np.eye(2)
        transform[j+1:j+3,7:9] = rot(angle if part=='sky' else 0)
    z = transform@p
    return model(z,True,beta)@transform if jac else model(z,beta=beta)
def fit_ab(A,B,angle,noise=6.,shape=None,beta=3.):
    """Weighted Gaussian approximation. Optional (a,b,h) fixes the PSF."""
    frames = np.stack([A,B]).astype(float)
    sd = weights(frames,noise)
    if not np.isfinite(angle):
        raise ValueError('invalid rotation')
    angles = (0.,float(angle))
    mean = frames.mean(0)
    j,i = np.unravel_index(gaussian_filter(mean,1).argmax(),mean.shape)
    shape0 = [.32,.32,0] if shape is None else list(shape)
    if len(shape0)!=3 or not np.isfinite(shape0).all() or min(shape0[:2])<=0:
        raise ValueError('invalid PSF')
    initial = np.array([1000,*shape0,np.clip(mean[j,i]-1000,5,4900),
                        *np.clip([i-13,j-13],-8,8)],float)
    low = np.array([980,.16,.16,-.22,0,-12,-12,-11,-11,0,0])
    high = np.array([1020,.65,.65,.22,5000,12,12,11,11,5000,5000])
    n = frames.size
    normalizer = np.log(2*np.pi*sd**2).sum()

    def solve(name,start):
        free = np.arange(len(start))
        if shape is not None:
            free = free[(free==0)|(free>=4)]
        def full(v):
            p = start.copy()
            p[free] = v
            return p
        def fun(v):
            p = full(v)
            return ((np.stack([image(p,name,t,beta=beta) for t in angles])-frames)/sd).ravel()
        def jac(v):
            p = full(v)
            return np.vstack([image(p,name,t,True,beta)[:,free] for t in angles])/sd.reshape(-1,1)
        sol = least_squares(fun,start[free],jac=jac,bounds=(low[free],high[free]),
                            max_nfev=120,x_scale='jac',ftol=1e-7)
        k = len(free)
        neg2 = float(2*sol.cost+normalizer)
        return dict(p=full(sol.x).tolist(),ok=bool(sol.success),steps=sol.nfev,
                    boundary=free[sol.active_mask!=0].tolist(),k=k,
                    loglike=-neg2/2,bic=float(neg2+k*np.log(n)),aic=neg2+2*k)

    fits = {'single':solve('single',initial)}
    p = np.array(fits['single']['p'])
    residual = frames-model(p,beta=beta)
    starts = []
    for frame,t in zip(residual,angles):
        y,x = np.unravel_index(gaussian_filter(frame,.9).argmax(),frame.shape)
        vec = np.array([x-13,y-13])-p[5:7]
        starts.extend([vec,rot(-t)@vec])
    starts.extend(([2.,0.],[0.,2.]))
    amp = np.clip(residual.max(),10,2000)
    for name in NAMES[1:]:
        flux = [amp/2,amp/2] if name=='mixed' else [amp]
        vectors = np.unique(np.round(np.clip(starts,-10.99,10.99),5),axis=0)
        trials = [solve(name,np.r_[p,v,flux]) for v in vectors]
        best = min(trials,key=lambda d:(not d['ok'],d['bic']))
        best['failed_starts'] = sum(not d['ok'] for d in trials)
        best['starts'] = len(trials)
        fits[name] = best
    scores = np.array([fits[m]['bic'] for m in NAMES])
    for name,w in zip(NAMES,softmax(-scores/2)):
        fits[name]['approx_bic_weight'] = float(w)
    order = np.argsort(scores)
    best = NAMES[order[0]]
    margin = float(scores[order[1]]-scores[order[0]])
    gain = float(scores[0]-scores[order[0]])
    reason = 'selected'
    if not all(f['ok'] for f in fits.values()):
        reason = 'optimizer_failure'
    elif fits[best]['boundary']:
        reason = 'boundary'
    elif margin<=6 or (best!='single' and gain<=10):
        reason = 'weak_or_tied'
    elif best!='single' and abs(np.sin(np.deg2rad(angle)/2))<1e-10:
        reason = 'no_rotation'
    elif best!='single' and max(fits[best]['p'][9:])>=fits[best]['p'][4]:
        reason = 'primary_ambiguous'
    return dict(fits=fits,choice=best if reason=='selected' else 'uncertain',
                reason=reason,margin=margin,gain=gain)


def optics(q):
    a,b,h,beta=q
    _,s,r=np.linalg.svd([[a,h],[0,b]])
    return np.array([2*np.sqrt(2**(1/beta)-1)/np.sqrt(a*b),1-s[1]/s[0],
                     np.degrees(np.arctan2(r[1,1],r[1,0]))%180,beta])


def flexible(ims,n):
    estimates=[]
    for im in ims:
        sd=np.sqrt(100+n*n+np.maximum(im-1000,0))
        def fun(p):
            return ((model(p[:7],beta=p[7])-im)/sd).ravel()
        sol=least_squares(fun,[1000,.32,.32,0,im.max()-1000,0,0,3],
            bounds=([900,.06,.06,-.6,0,-2,-2,1.1],[1100,1.3,1.3,.6,50000,2,2,6]),
            x_scale='jac')
        if not sol.success or sol.active_mask.any():
            raise ValueError('calibration failed')
        estimates.append(sol.x[[1,2,3,7]])
    q=np.median(estimates,axis=0)
    diff=np.array([optics(x) for x in estimates])-optics(q)
    diff[:,2]=(diff[:,2]+90)%180-90
    return q,np.array(estimates),np.std(diff,axis=0,ddof=1)


def predict(fit,angle,m):
    return image(np.array(fit['fits'][m]['p']),m,angle,beta=fit['beta'])


def assess(fit,obs,angle,n):
    if not fit['proposed']:
        return {}
    pred=predict(fit,angle,fit['template'])
    result={}
    for m in v2.NULLS:
        null=predict(fit,angle,m)
        result[m]=float(np.sum(((obs-null)**2-(obs-pred)**2)/(100+n*n+np.maximum(null-1000,0))))
    return result


def run(job):
    folder,i=job
    info,frame,profile=scene(i)
    A,B=frame(0),frame(1)
    n,a=info['noise'],info['angle']
    ims=list(stars(info,profile))
    fixed,_=calibrate(ims,n)
    q,stars_fit,scatter=flexible(ims,n)
    fits={}
    for key,shape,beta in [('v2',None,3.),('v21',fixed,3.),('v22',q[:3],q[3])]:
        f=v1.fit_ab(A,B,a,n,shape) if key!='v22' else fit_ab(A,B,a,n,shape,beta)
        choice=v2.decide(f,a)['sky']
        fits[key]=dict(f,beta=beta,proposed=choice['status']=='yes',template=choice['model'])
    blob=encode(dict(fits=fits,calibration=stars_fit.tolist(),angles=[-30,90],
                     inputs=digest(np.stack([A,B,*ims]).tobytes())))
    path=folder/f'{i:04}.json'
    write(path,blob)
    fits=v2._check(path.read_bytes(),digest(blob))['fits']
    C,D=frame(2),frame(3)
    samples=[('ordinary',C)]
    center=np.array([info['x'],info['y']])
    offset=np.array([info['dx'],info['dy']])
    if info['group']=='vanished':
        # Common V2 reference position even for a rejected model. No selection on passes.
        f=fits['v2']
        p=np.array(f['fits'][f['template']]['p'])
        anchor=p[5:7]+rot(-30)@p[7:9]
        direction=rot(np.random.default_rng([info['seed'],400]).uniform(0,360))@np.array([1.,0.])
        for k,d in enumerate([0,.5,1,2,4]):
            rng=np.random.default_rng([info['seed'],500+k])
            signal=info['flux']*(profile(center)+profile(anchor+d*direction)/info['ratio'])
            samples.append((str(d),rng.poisson(100+signal)+rng.normal(900,n,(27,27))))
    rows=[]
    for label,obs in samples:
        row=dict(info,scenario=label,sha=digest(blob),cd=digest(np.stack([obs,D]).tobytes()),
                 fixed_width=optics([*fixed,3])[0],**dict(zip(['width','ellipticity','orientation','estimated_beta'],optics(q))),
                 **dict(zip(['sd_width','sd_ellipticity','sd_orientation','sd_beta'],scatter)))
        for key,f in fits.items():
            p=np.array(f['fits'][f['template']]['p'])
            err=np.linalg.norm(p[5:7]+p[7:9]-center-offset)
            row[key+'_pre']=int(f['proposed'])
            row[key+'_error']=err
            if label!='ordinary':
                row[key+'_distance']=np.linalg.norm(p[5:7]+rot(-30)@p[7:9]-anchor-float(label)*direction)
            else:
                row[key+'_distance']=None
            for tag,im,t in [('C',obs,-30),('D',D,90)]:
                gains=assess(f,im,t,n)
                for m in v2.NULLS:
                    row[key+'_'+tag+'_'+m]=gains.get(m)
                row[key+'_'+tag]=int(bool(gains) and min(gains.values())>10)
            row[key+'_CD']=row[key+'_C']*row[key+'_D']
        rows.append(row)
    return rows


if __name__=='__main__':
    folder=Path(__import__('sys').argv[1])
    folder.mkdir()
    with ProcessPoolExecutor(8) as pool:
        rows=[r for batch in pool.map(run,((folder,i) for i in range(N))) for r in batch]
    with (folder/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

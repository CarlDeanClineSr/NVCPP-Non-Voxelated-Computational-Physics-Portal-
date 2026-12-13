"""Development-only registered 27x27 cutouts. No access to truth or C in fit_ab."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import least_squares
from scipy.special import softmax

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rotation as ref

NAMES = ('single', 'fixed', 'sky', 'mixed')


def rot(angle):
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    return np.array([[c, -s], [s, c]])


def image(p, name, angle, jac=False):
    # p = bg, a, b, shear, primary amplitude, x, y, [dx, dy, amplitudes...]
    if name == 'single':
        return ref.model(p, jac)
    parts = ('fixed', 'sky') if name == 'mixed' else (name,)
    transform = np.zeros((7+3*len(parts), len(p)))
    transform[:7,:7] = np.eye(7)
    for i,part in enumerate(parts):
        j = 7+3*i
        transform[j,9+i] = 1
        transform[j+1:j+3,5:7] = np.eye(2)
        transform[j+1:j+3,7:9] = rot(angle if part=='sky' else 0)
    z = transform@p
    return ref.model(z,True)@transform if jac else ref.model(z)


def weights(frames, noise):
    if not np.isfinite(noise) or noise <= 0 or frames.shape != (2,27,27):
        raise ValueError('Need two registered 27x27 cutouts and positive read noise')
    if not np.isfinite(frames).all():
        raise ValueError('Nonfinite pixels require an explicit mask-aware extension')
    return np.sqrt(100+noise**2+np.maximum(frames-1000,0))


def fit_ab(A,B,angle,noise=6.,shape=None):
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
            return ((np.stack([image(p,name,t) for t in angles])-frames)/sd).ravel()
        def jac(v):
            p = full(v)
            return np.vstack([image(p,name,t,True)[:,free] for t in angles])/sd.reshape(-1,1)
        sol = least_squares(fun,start[free],jac=jac,bounds=(low[free],high[free]),
                            max_nfev=120,x_scale='jac',ftol=1e-7)
        k = len(free)
        neg2 = float(2*sol.cost+normalizer)
        return dict(p=full(sol.x).tolist(),ok=bool(sol.success),steps=sol.nfev,
                    boundary=free[sol.active_mask!=0].tolist(),k=k,
                    loglike=-neg2/2,bic=float(neg2+k*np.log(n)),aic=neg2+2*k)

    fits = {'single':solve('single',initial)}
    p = np.array(fits['single']['p'])
    residual = frames-ref.model(p)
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


def sequential(A,B,angle,noise):
    """Same first-fit gate and repeat scoring as rotation.classify."""
    info,_,p,q = ref.compare(A,A,noise)
    bright,faint = sorted(q[4:].reshape(2,3),key=lambda z:-z[0])
    v = faint[1:]-bright[1:]
    base = np.r_[q[:4],bright,v]
    models = dict(single=p,fixed=np.r_[base,faint[0]],sky=np.r_[base,faint[0]],
                  mixed=np.r_[base,faint[0]/2,faint[0]/2])
    sd = np.sqrt(100+noise**2+np.maximum(A-1000,0))
    scores = {k:float(np.sum(((B-image(x,k,angle))/sd)**2)) for k,x in models.items()}
    a,b,_ = sorted(ref.CLASSES,key=scores.get)
    ok = info['candidate'] and scores[b]-scores[a]>6 and scores['single']-scores[a]>10
    return dict(choice=a if ok else 'uncertain',eligible=info['candidate'],
                p=models[a].tolist(),scores=scores)


def seal(A,B,angle,noise=6.,shape=None):
    joint = fit_ab(A,B,angle,noise,shape)
    seq = sequential(A,B,angle,noise)
    null = min(('single','fixed'),key=lambda k:joint['fits'][k]['bic'])
    data = dict(joint=joint,sequential=seq,null=null,angle=float(angle),noise=float(noise),
                ab_hash=hashlib.sha256(np.stack([A,B]).tobytes()).hexdigest())
    blob = json.dumps(data,sort_keys=True,allow_nan=False).encode()
    return blob,hashlib.sha256(blob).hexdigest()


def confirm(blob,digest,C,angle=-30.):
    if hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError('A+B record changed')
    data = json.loads(blob)
    if C.shape!=(27,27) or not np.isfinite(C).all():
        raise ValueError('invalid repeat')
    fits = data['joint']['fits']
    null = data['null']
    baseline = image(np.array(fits[null]['p']),null,angle)
    var = 100+data['noise']**2+np.maximum(baseline-1000,0)
    out = {}
    for key in ('joint','sequential'):
        choice = data[key]['choice']
        gain = None
        if choice in ('sky','mixed'):
            p = fits[choice]['p'] if key=='joint' else data[key]['p']
            pred = image(np.array(p),choice,angle)
            gain = float(np.sum(((C-baseline)**2-(C-pred)**2)/var))
            if gain<=10 or not fits[null]['ok']:
                choice = 'uncertain'
        out[key] = (choice,gain)
    return out

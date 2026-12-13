"""Synthetic NVCPP sensitivity grid. Freeze before scoring.
Primary measure: fraction passing both fits with both positions within 1 px.
Report observed >=50% and >=90% cells without extrapolation. Controls
measure false accepted pairs. Diagnostic ghost has no astronomical companion.
"""
import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist

Y,X = np.mgrid[-13:14,-13:14]
N = X.size

def model(p, jac=False):
    # Common elliptical Moffat profile with a triangular coordinate transform.
    bg,a,b,h = p[:4]
    out = np.full(X.shape,bg,dtype=float)
    cols = [np.ones_like(out)]+[np.zeros_like(out) for _ in range(3)]
    for amp,x,y in p[4:].reshape(-1,3):
        dx,dy = X-x,Y-y
        u,v = a*dx+h*dy,b*dy
        r = 1/(1+u*u+v*v)
        out += amp*r**3
        if jac:
            w = -6*amp*r**4
            cols[1] += w*u*dx
            cols[2] += w*v*dy
            cols[3] += w*u*dy
            cols.extend([r**3,-w*u*a,-w*(u*h+v*b)])
    return np.array(cols).reshape(len(cols),-1).T if jac else out


def compare(A,B,noise):
    # Fit only A. Fixed approximate variance from A, shared by both models.
    sd = np.sqrt(100+noise**2+np.maximum(A-1000,0))
    def fit(p):
        n = (len(p)-4)//3
        return least_squares(lambda q: ((model(q)-A)/sd).ravel(),p,
            jac=lambda q: model(q,True)/sd.reshape(-1,1),
            bounds=([980,.16,.16,-.22]+[0,-12,-12]*n,
                    [1020,.65,.65,.22]+[5000,12,12]*n),
            x_scale='jac',max_nfev=100,ftol=1e-6)
    j,i = np.unravel_index(gaussian_filter(A,1).argmax(),A.shape)
    x,y = np.clip([i-13,j-13],-8,8)
    one = fit([1000,.32,.32,0,max(10,A[j,i]-1000),x,y])
    p = one.x
    resid = gaussian_filter(A-model(p),.9)
    j,i = np.unravel_index(resid.argmax(),A.shape)
    starts = [np.r_[p,max(10,resid[j,i]),np.clip([i-13,j-13],-12,12)]]
    for dx,dy in [(1,0),(0,1)]:
        center = np.clip(p[5:7],-7,7)
        starts.append(np.r_[p[:4],p[4]/2,center-[dx,dy],p[4]/2,center+[dx,dy]])
    fits = [fit(z) for z in starts]
    two = min(fits,key=lambda f:(not f.success,f.cost))
    q = two.x
    pos = q[4:].reshape(2,3)[:,1:]
    sep = np.linalg.norm(pos[0]-pos[1])
    gain = 2*(one.cost-two.cost)-3*np.log(N)
    repeat = np.sum(((B-model(p))/sd)**2-((B-model(q))/sd)**2)
    ok = bool(one.success and two.success)
    candidate = ok and p[4]>60 and min(q[4],q[7])>30 and sep>=1 and gain>10
    accepted = candidate and repeat>10
    return dict(ok=int(ok),candidate=int(candidate),accepted=int(accepted),
                delta_bic=gain,repeat_gain=repeat,separation=sep),pos,p,q


GAPS = (.5,1,1.5,2,3,4,5,6,8,10)
RATIOS = (1,3,5,8,12,20,50,100)


def plan():
    for mode in ('base','noise','wings','drift'):
        gaps = GAPS if mode=='base' else (3,5,8)
        ratios = RATIOS if mode=='base' else (3,8,20)
        for g in gaps:
            for r in ratios:
                yield mode,g,r,24
        yield mode,0,0,100
    for mode in ('static','transient'):
        yield mode,5,8,100


def jobs():
    for block,(mode,g,r,n) in enumerate(plan()):
        for i in range(n):
            # Matched geometries for comparing perturbations at fixed gap/ratio.
            seed = 12000000+int(2*g)*100000+100*r+i
            yield mode,g,r,seed


def evaluate(job):
    mode,g,r,seed = job
    rng = np.random.default_rng(seed)
    noise = 12 if mode=='noise' else 6
    beta = 1.9 if mode=='wings' else 3
    angle,theta = rng.uniform(0,2*np.pi,2)
    width = rng.uniform(2.6,4.0)
    scale = width/(2*np.sqrt(2**(1/beta)-1))
    axis = rng.uniform(.75,1)
    c,s = np.cos(theta),np.sin(theta)
    primary = rng.uniform(-.5,.5,2)
    companion = primary+g*np.array([np.cos(angle),np.sin(angle)])
    def profile(point):
        dx,dy = X-point[0],Y-point[1]
        # Normalize on a larger support to avoid boosting cropped outer objects.
        def shape(dx,dy):
            return (1+((c*dx+s*dy)/scale)**2+((c*dy-s*dx)/(scale*axis))**2)**(-beta)
        return 8000*shape(dx,dy)/shape(X+round(point[0])-point[0],Y+round(point[1])-point[1]).sum()
    def exposure(k):
        offset = np.array([.3,.4]) if mode=='drift' and k else np.zeros(2)
        signal = profile(primary+offset)
        if r and not (mode=='transient' and k):
            signal += profile(companion+offset)/r
        gen = np.random.default_rng([seed,k,99])
        return gen.poisson(100+signal)+gen.normal(900,noise,X.shape)
    stats,pos,_,_ = compare(exposure(0),exposure(1),noise)
    real = mode not in ('static','transient') and r>0
    d = cdist(pos,[primary,companion])
    err = min(np.diag(d).max(),np.diag(d[:,::-1]).max())
    return dict(mode=mode,gap=g,ratio=r,seed=seed,**stats,
                recovered=int(real and stats['accepted'] and err<=1))


def run(workers=1):
    if workers==1:
        rows = list(map(evaluate,jobs()))
    else:
        with ProcessPoolExecutor(workers) as pool:
            rows = list(pool.map(evaluate,jobs(),chunksize=5))
    groups = defaultdict(list)
    for row in rows:
        groups[row['mode'],row['gap'],row['ratio']].append(row)
    summary = []
    for (mode,g,r),group in groups.items():
        counts = {k:sum(t[k] for t in group) for k in ('ok','candidate','accepted','recovered')}
        summary.append(dict(mode=mode,gap=g,ratio=r,n=len(group),**counts))
    for name,data in [('trials',rows),('grid',summary)]:
        with open(name+'.csv','w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    return summary


if __name__=='__main__':
    run(4)

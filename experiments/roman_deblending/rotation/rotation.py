"""Synthetic roll discrimination. Frozen primary: 5 px, 8:1, noise 6.
At each tested angle require >=90% lower confidence bound for BOTH correct
sky and correct fixed classifications, counting all failures. One-sided
exact binomial bounds at .05/(7*2) cover selection across angles.
Mixed and other cells exploratory. No monotonicity assumption.
"""
from scipy.stats import beta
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


ANGLES = (0,5,10,15,30,45,90)
CLASSES = ('fixed','mixed','sky')
DESIGN = [(5,8,6,300),(3,8,6,60),(8,8,6,60),(5,3,6,60),
          (5,12,6,60),(5,8,12,60)]


def rotate(v,angle):
    t = np.deg2rad(angle)
    return np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])@v


def scene(block,i):
    gap,ratio,noise,_ = DESIGN[block]
    seed = 32000000+1000*block+i
    rng = np.random.default_rng(seed)
    center = rng.uniform(-.45,.45,2)
    offset = rotate(np.array([gap,0]),rng.uniform(0,360))
    scale = rng.uniform(2.6,4)/(2*np.sqrt(2**(1/3)-1))
    axis = rng.uniform(.75,1)
    t = rng.uniform(0,2*np.pi)
    c,s = np.cos(t),np.sin(t)
    def profile(point):
        dx,dy = X-point[0],Y-point[1]
        k=(1+((c*dx+s*dy)/scale)**2+((c*dy-s*dx)/(scale*axis))**2)**-3
        return k/k.sum()
    def signal(angle,f):
        return 8000*(profile(center)+((1-f)*profile(center+offset)
                    +f*profile(center+rotate(offset,angle)))/ratio)
    def draw(mu,key):
        gen=np.random.default_rng([seed,key])
        return gen.poisson(100+mu)+gen.normal(900,noise,mu.shape)
    A=draw(signal(0,0),0)
    # One shared repeat at zero roll. Independent repeats otherwise.
    B=np.array([[draw(signal(angle,j/2),1+3*k+(j if k else 0))
                 for j in range(3)] for k,angle in enumerate(ANGLES)])
    return A,B


def classify(A,B,noise):
    # First-frame gates from the previous experiment. No repeat enters fit.
    stats,_,p,q=compare(A,A,noise)
    components=q[4:].reshape(2,3)
    bright,faint=components[np.argsort(-components[:,0])]
    sd=np.sqrt(100+noise**2+np.maximum(A-1000,0))
    single=model(p)
    fixed=model(q)
    decisions=[]
    for k,angle in enumerate(ANGLES):
        moved=faint.copy()
        moved[1:]=bright[1:]+rotate(faint[1:]-bright[1:],angle)
        sky=model(np.r_[q[:4],bright,moved])
        predictions=np.array([fixed,(fixed+sky)/2,sky])
        for j,image in enumerate(B[k]):
            scores=np.sum(((image-predictions)/sd)**2,axis=(1,2))
            u,v,_=np.argsort(scores)
            margin=scores[v]-scores[u]
            gain=np.sum(((image-single)/sd)**2)-scores[u]
            choice='uncertain'
            if stats['candidate'] and gain>10 and margin>6:
                choice=CLASSES[u]
            decisions.append((angle,CLASSES[j],choice,stats['candidate'],
                              round(float(margin),5),round(float(gain),5)))
    return decisions


def trial(job):
    block,i=job
    A,B=scene(block,i)
    return [(block,i,*r) for r in classify(A,B,DESIGN[block][2])]


def run(workers=1):
    jobs=[(b,i) for b,(_,_,_,n) in enumerate(DESIGN) for i in range(n)]
    if workers==1:
        out=list(map(trial,jobs))
    else:
        with ProcessPoolExecutor(workers) as pool:
            out=list(pool.map(trial,jobs,chunksize=3))
    rows=[r for group in out for r in group]
    with open('roll_trials.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('block index angle truth decision eligible margin gain'.split())
        w.writerows(rows)
    summary=[]
    for b,(gap,ratio,noise,n) in enumerate(DESIGN):
        for a in ANGLES:
            for truth in CLASSES:
                choices=[r[4] for r in rows if (r[0],r[2],r[3])==(b,a,truth)]
                assert len(choices)==n
                k=choices.count(truth)
                lower=beta.ppf(.05/14,k,n-k+1) if k else 0.
                summary.append(dict(block=b,gap=gap,ratio=ratio,noise=noise,
                    angle=a,truth=truth,n=n,correct=k,lower=lower,
                    **{key:choices.count(key) for key in (*CLASSES,'uncertain')}))
    with open('roll_grid.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    return summary


if __name__=='__main__':
    run(4)

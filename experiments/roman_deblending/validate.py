"""Frozen synthetic holdout. Primary endpoint: paired hybrid minus centroid
recall at 1.5 px in 300 fresh fields. Report precision, position errors,
single and blank controls, and a separate profile-shift challenge.
No detector tuning on these seeds. No flight data or network calls.
"""
import csv
import numpy as np
from scipy import ndimage as nd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
def scene(seed, kind='field', gap=0, ratio=1, noise=6):
    rng=np.random.default_rng(seed)
    n=128 if kind=='field' else 40
    a=rng.normal(1000,noise,(n,n))
    bad=np.zeros_like(a,bool)
    if kind=='field':
        stars=[(*rng.uniform(6.75,n-6.75,2),rng.uniform(750,12000)) for _ in range(24)]
    else:
        x,y=20+rng.uniform(-.5,.5,2)
        t=rng.uniform(0,2*np.pi)
        stars=[] if kind=='empty' else [(x,y,8000)]
        if kind=='pair':
            stars.append((x+gap*np.cos(t),y+gap*np.sin(t),8000/ratio))
    for x,y,f in stars:
        sl=np.s_[max(0,int(y)-7):min(n,int(y)+8),max(0,int(x)-7):min(n,int(x)+8)]
        Y,X=np.mgrid[sl]
        w=np.exp(-((X-x)**2+(Y-y)**2)/(2*1.35**2))
        a[sl]+=f*w/w.sum()
    if kind=='field':
        for _ in range(10):
            y,x=rng.integers(n,size=2)
            a[y,x]+=25000
            bad[y,x]=True
    return a,bad,np.array(stars).reshape(-1,3)[:,:2]

def detect(a,bad):
    v=a[~bad]
    b=np.median(v)
    cutoff=b+5*1.4826*np.median(abs(v-b))
    good=np.where(bad,-np.inf,a)
    labels,num=nd.label(good>cutoff,np.ones((3,3)))
    ids=np.flatnonzero(np.bincount(labels.ravel())>=2)
    ids=ids[ids!=0]
    centers=np.array(nd.center_of_mass(a-b,labels,ids) if len(ids) else []).reshape(-1,2)[:,::-1]
    # Split a region into distinct local peaks, retaining one pixel per plateau.
    maxima=np.isin(labels,ids)&(good==nd.maximum_filter(good,3))
    peaks=np.argwhere(maxima)
    if len(peaks) and np.unique(good[maxima]).size<len(peaks):
        groups,_=nd.label(maxima,np.ones((3,3)))
        peaks=peaks[np.unique(groups[maxima],return_index=True)[1]]
    # Keep a subpixel centroid for single-peak islands only.
    island=labels[tuple(peaks.T)]
    unique=np.bincount(island)[island]==1
    hybrid=peaks[:,::-1].astype(float)
    hybrid[unique]=centers[np.searchsorted(ids,island[unique])]
    return {'centroid':centers,'peaks':peaks[:,::-1],'hybrid':hybrid},labels

def score(truth,det,radius):
    # Maximize valid one-to-one matches then minimize distance.
    d=cdist(truth,det)
    i,j=linear_sum_assignment(np.where(d<=radius,d,(len(truth)+1)*(radius+1)))
    e=d[i,j]
    e=e[e<=radius]
    return dict(injected=len(truth),found=len(det),tp=len(e),fp=len(det)-len(e),
                missed=len(truth)-len(e),squared_error=float(e@e))


def challenge(seed, count):
    """Independent continuous Moffat profiles, elliptical with random orientation."""
    rng = np.random.default_rng(seed)
    n = 128
    model = np.zeros((n,n))
    xy = rng.uniform(12,116,(count,2))
    for x,y in xy:
        theta = rng.uniform(0,np.pi)
        width = rng.uniform(2.6,4.0)
        scale = width/(2*np.sqrt(2**(1/3)-1))
        c,s = np.cos(theta),np.sin(theta)
        sl = np.s_[int(y)-11:int(y)+12,int(x)-11:int(x)+12]
        Y,X = np.mgrid[sl]
        u = ((X-x)*c+(Y-y)*s)/scale
        v = ((Y-y)*c-(X-x)*s)/(scale*rng.uniform(.75,1))
        kernel = (1+u*u+v*v)**-3
        model[sl] += rng.uniform(750,12000)*kernel/kernel.sum()
    image = rng.poisson(model+100)+rng.normal(900,6,model.shape)
    return image,np.zeros_like(image,bool),xy


def validate():
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    rows = []
    for case,base,count in [('fresh',710000,24),('shift',720000,24),
                            ('single',730000,1),('blank',740000,0)]:
        for seed in range(base,base+300):
            image,bad,xy = scene(seed) if case=='fresh' else challenge(seed,count)
            methods,_ = detect(image,bad)
            for method,points in methods.items():
                result = score(xy,points,1.5)
                # Independent cardinality check using a sparse graph.
                graph = csr_matrix(cdist(xy,points)<=1.5)
                check = maximum_bipartite_matching(graph,perm_type='column')
                assert (check>=0).sum()==result['tp']
                rows.append(dict(case=case,seed=seed,method=method,**result))
    with open('holdout.csv','w',newline='') as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for case in ('fresh','shift','single','blank'):
        hits = {}
        for name in ('centroid','peaks','hybrid'):
            subset = [r for r in rows if r['case']==case and r['method']==name]
            hits[name] = np.array([r['tp'] for r in subset])
            tp = hits[name].sum()
            fp = sum(r['fp'] for r in subset)
            rms = np.sqrt(sum(r['squared_error'] for r in subset)/tp) if tp else np.nan
            print(case,name,'matches',tp,'extra',fp,'rms',round(rms,4))
        if case in ('fresh','shift'):
            delta = (hits['hybrid']-hits['centroid'])*100/24
            boot = np.random.default_rng(921).choice(delta,(10000,len(delta))).mean(axis=1)
            print('Hybrid gain in percentage points and paired field bootstrap 95% interval',
                  round(delta.mean(),3),np.percentile(boot,[2.5,97.5]).round(3))

if __name__=='__main__':
    validate()

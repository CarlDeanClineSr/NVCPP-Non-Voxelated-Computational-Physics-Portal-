"""Frozen paired-exposure synthetic validation. No telescope observations.
Primary endpoints: repeat-confirmed false pairs among 300 independent singles
and both positions recovered within 1 px among 360 injected pairs.
Fixed gates below. No training or threshold selection on evaluation seeds.
"""
import csv
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist

Y, X = np.mgrid[-10:11,-10:11]
N = X.size


def draw(rng, signal):
    return rng.poisson(signal+100)+rng.normal(900,6,signal.shape)


def simulate(seed, case, gap=0, ratio=1):
    rng = np.random.default_rng(seed)
    truth = []
    if case == 'replay':
        # Recreate V1 challenge(seed,1), including RNG sequence and full frame.
        x,y = rng.uniform(12,116,2)
        yy,xx = np.mgrid[:128,:128]
        window = np.s_[round(y)-10:round(y)+11,round(x)-10:round(x)+11]
        origin = np.array([round(x),round(y)])
    else:
        x,y = rng.uniform(-.5,.5,2)
        xx,yy,window,origin = X,Y,np.s_[:,:],np.zeros(2)
    theta = rng.uniform(0,np.pi)
    beta = 1.9 if case=='wings' else 3
    scale = rng.uniform(2.6,4)/(2*np.sqrt(2**(1/beta)-1))
    c,s = np.cos(theta),np.sin(theta)
    axis = rng.uniform(.75,1)
    flux = rng.uniform(750,12000) if case=='replay' else rng.uniform(4000,12000)
    signal = np.zeros_like(xx,float)
    angle = rng.uniform(0,2*np.pi) if case=='pair' else 0
    for i in range(0 if case=='blank' else 1+int(case=='pair')):
        px,py = x+i*gap*np.cos(angle),y+i*gap*np.sin(angle)
        truth.append(np.array([px,py])-origin)
        dx,dy = xx-px,yy-py
        kernel = (1+((c*dx+s*dy)/scale)**2+((c*dy-s*dx)/(scale*axis))**2)**(-beta)
        if case=='replay':
            kernel[(abs(xx-int(x))>11)|(abs(yy-int(y))>11)] = 0
        signal += (flux/ratio**i)*kernel/kernel.sum()
    return draw(rng,signal)[window],draw(rng,signal)[window],np.array(truth)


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


def compare(A,B):
    # Fit only A. Fixed approximate variance from A, shared by both models.
    sd = np.sqrt(136+np.maximum(A-1000,0))
    def fit(p):
        n = (len(p)-4)//3
        return least_squares(lambda q: ((model(q)-A)/sd).ravel(),p,
            jac=lambda q: model(q,True)/sd.reshape(-1,1),
            bounds=([980,.16,.16,-.22]+[0,-9,-9]*n,
                    [1020,.65,.65,.22]+[5000,9,9]*n),
            x_scale='jac',max_nfev=100,ftol=1e-6)
    j,i = np.unravel_index(gaussian_filter(A,1).argmax(),A.shape)
    x,y = np.clip([i-10,j-10],-8,8)
    one = fit([1000,.32,.32,0,max(10,A[j,i]-1000),x,y])
    p = one.x
    resid = gaussian_filter(A-model(p),.9)
    j,i = np.unravel_index(resid.argmax(),A.shape)
    starts = [np.r_[p,max(10,resid[j,i]),np.clip([i-10,j-10],-9,9)]]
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


def run():
    cases = [('replay',k,0,1) for k in (730127,730227)]
    for name,start,n in [('single',810000,300),('blank',820000,100),('wings',830000,100)]:
        cases.extend((name,start+i,0,1) for i in range(n))
    cases.extend(('pair',840000+1000*g+100*r+i,g,r)
                 for g in (2,3,4,5) for r in (1,3,8) for i in range(30))
    assert len(set(t[1] for t in cases))==len(cases)
    rows = []
    for case,seed,gap,ratio in cases:
        A,B,truth = simulate(seed,case,gap,ratio)
        stats,pos,p,q = compare(A,B)
        err = np.nan
        if case=='pair':
            d = cdist(pos,truth)
            err = min(np.diag(d).max(),np.diag(d[:,::-1]).max())
        row = dict(case=case,seed=seed,gap=gap,ratio=ratio,**stats,
                   worst_error=err,recovered=int(stats['accepted'] and err<=1))
        rows.append({k:round(float(v),5) if isinstance(v,(float,np.floating)) else v
                     for k,v in row.items()})
    with open('scores.csv','w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for case in ('single','blank','wings','replay','pair'):
        group = [r for r in rows if r['case']==case]
        print(case,len(group),{k:sum(r[k] for r in group)
                              for k in ('ok','candidate','accepted','recovered')})

if __name__=='__main__':
    run()

"""Six noisy star fits. Propagate independent fit covariances through spatial weights."""
import numpy as np
from scipy.optimize import least_squares
from joint_v22 import model, optics
from displacement_v24 import profile,crop

SITES=np.array([[-16,-13],[0,-13],[16,-13],[-16,13],[0,13],[16,13]],float)
METHODS=('global','local','idw','bilinear')


def weights(method,point):
    x,y=point
    if abs(x)>16 or abs(y)>13:
        raise ValueError('outside calibration grid')
    d=np.linalg.norm(SITES-point,axis=1)
    if method=='global':
        return np.ones(6)/6
    if method=='local':
        w=np.zeros(6)
        w[np.argsort(d,kind='stable')[:2]]=.5
        return w
    if method=='idw':
        w=1/np.maximum(d,1e-10)
        return w/w.sum()
    if method!='bilinear':
        raise ValueError(method)
    return np.kron([(13-y)/26,(13+y)/26],[max(-x,0)/16,1-abs(x)/16,max(x,0)/16])


def measure(im,n):
    sd=np.sqrt(100+n*n+np.maximum(im-1000,0))
    def fun(p):
        return ((model(p[:7],beta=p[7])-im)/sd).ravel()
    fit=least_squares(fun,[1000,.32,.32,0,im.max()-1000,0,0,3],x_scale='jac',
                      bounds=([900,.06,.06,-.6,0,-2,-2,1.1],[1100,1.3,1.3,.6,50000,2,2,6]))
    if not fit.success or fit.active_mask.any():
        raise ValueError('star fit failure')
    idx=[1,2,3,7]
    cov=np.linalg.inv(fit.jac.T@fit.jac)[np.ix_(idx,idx)]
    return fit.x[idx],cov


def stars(seed,n,truth):
    records=[]
    for j,site in enumerate(SITES):
        rng=np.random.default_rng([seed,100+j])
        expected=50000*profile(rng.uniform(-.4,.4,2),truth(site))
        im=crop(rng.poisson(100+expected)+rng.normal(900,n,expected.shape),[0,0])
        q,cov=measure(im,n)
        records.append(dict(site=site,truth=truth(site),q=q,cov=cov,observed=im))
    return records


def estimate(records,method,point):
    w=weights(method,point)
    q=w@np.array([r['q'] for r in records])
    cov=sum(u*u*r['cov'] for u,r in zip(w,records))
    if not np.isfinite(cov).all() or np.linalg.eigvalsh(cov).min()<=0:
        raise ValueError('unusable covariance')
    step=np.eye(4)*1e-6
    diff=np.array([optics(q+h)-optics(q-h) for h in step])
    diff[:,2]=(diff[:,2]+90)%180-90
    jac=diff.T/2e-6
    return dict(q=q,weights=w,cov=cov,optics=optics(q),sd=np.sqrt(np.diag(jac@cov@jac.T)))

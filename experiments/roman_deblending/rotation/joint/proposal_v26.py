"""A-C proposal experiment. No confirmation or truth inputs."""
import motion_runner as r
from motion_runner import v,np,p,require
from scipy.special import logsumexp
from unittest.mock import patch
import copy

def optics(center):
    q=np.array(center['q'])
    cov=np.array(center['cov'])
    eig,U=np.linalg.eigh(cov)
    require(eig.min()>0,'invalid covariance')
    offsets=(U*np.sqrt(5*eig)).T
    points=np.vstack([q,q+offsets,q-offsets])
    w=np.array([.2]+[.1]*8)
    require(np.all(points[:,:2]>0) and np.all(points[:,3]>1) and
            np.allclose(w@points,q) and np.allclose(((points-q).T*w)@(points-q),cov),'invalid points')
    return points,w

def trial(images,a,n,center,med,limit,prior=None):
    solver=v.least_squares
    def extended(*args,**kw):
        return solver(*args,**dict(kw,max_nfev=limit))
    with patch.object(v,'least_squares',extended),patch.object(v.old,'least_squares',extended):
        start=prior if prior is not None else v.decide(v.old.fit_ab(*images[:2],a,n,med[:3],med[3]),a,med[3])
        nodes,w=optics(center)
        models=list(start['fits'])
        bank=[]
        for q in nodes:
            fits=[]
            for offset in [None]+[v.rot(t)@[d,0] for d in (3,6) for t in range(0,360,60)]:
                init=copy.deepcopy(start)
                if offset is not None:
                    for m in ('fixed','sky','mixed'):
                        init['fits'][m]['p'][7:9]=offset.tolist()
                fits.append(v.abc(*images,a,n,q,init)['fits'])
            bank.append(fits)
    arms={}
    for label in ('V25','A','B','C'):
        count=9 if label in ('B','C') else 1
        indices={}
        scores={}
        for m in models:
            chosen=[]
            indices[m]=[]
            for fits in bank[:count]:
                idx=min(range(13 if label in ('A','C') else 1),
                        key=lambda k:(not fits[k][m]['ok'],fits[k][m]['bic']))
                chosen.append(fits[idx][m])
                indices[m].append(idx)
            bics=np.array([z['bic'] for z in chosen])
            require(np.isfinite(bics).all(),'bad BIC')
            score=float(-2*logsumexp(-.5*bics,b=w)) if count==9 else float(bics[0])
            scores[m]=dict(chosen[0],bic=score,ok=all(z['ok'] for z in chosen))
        fit=v.decide(dict(fits=scores),a,nodes[0,3])
        decision=v.v2.decide(fit,a)
        if label=='V25':
            require(fit==v.abc(*images,a,n,nodes[0],start) if limit==120 else True,'baseline changed')
        arms[label]=dict(fit=fit,decision=decision,indices=indices)
    return dict(start=start,nodes=nodes,weights=w,bank=bank,arms=arms,limit=limit)

def retained(obj):
    keys={(i,k,m) for arm in obj['arms'].values() for m,ids in arm['indices'].items()
          for i,k in enumerate(ids)}
    return [obj['bank'][i][k][m] for i,k,m in sorted(keys)]

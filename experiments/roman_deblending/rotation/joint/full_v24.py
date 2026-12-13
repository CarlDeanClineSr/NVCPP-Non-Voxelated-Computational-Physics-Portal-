"""Development only. No external field input."""
import joint_v24 as p
from joint_v24 import cal,det,v,np,Path,sys,json,csv,gzip,ProcessPoolExecutor
GROUPS=('sky','mixed','single','persistent','independent','aligned','mimic','D_only','E_only','mismatch')
N=1200


def scene(i,regional):
    if i not in range(N):
        raise ValueError('development only')
    seed=126240000+i
    kind=GROUPS[i%10] if i<1080 else 'stress'
    gap,angle,ratio,beta,flux,n=v.GRID[(i//10 if i<1080 else i-1080)%108]
    if kind=='stress':
        gap,angle,ratio,beta,n=3,10,12,1.9,12
    rng=np.random.default_rng(seed)
    center=rng.uniform(-.4,.4,2)
    offset=v.rot(rng.uniform(0,360))@[gap,0]
    width=rng.uniform(2.7,3.8)
    axis=rng.uniform(.67,.82) if kind=='stress' else rng.uniform(.8,.97)
    theta=rng.uniform(0,180)
    info=dict(id=i,seed=seed,kind=kind,regional=int(regional),angle=angle,
              gap=gap,ratio=ratio,noise=n,flux=flux,beta=beta,center=center,offset=offset)
    def truth(site):
        x,y=np.asarray(site)/16*(int(regional)*(1.45 if kind=='stress' else 1))
        b=beta+.26*x-.13*y
        R=v.rot(-theta-18*y)
        widths=width*np.array([1+.08*x,axis*(1-.05*y)])
        T=np.linalg.cholesky(R.T@np.diag(4*(2**(1/b)-1)/widths**2)@R).T
        return np.array([T[0,0],T[1,1],T[0,1],b])
    def frame(k,delta=p.ZERO):
        roll=(0,angle,-30,90,-90)[k]
        g=np.random.default_rng([seed,1+k])
        primary,sky,fixed,_=det.positions(center,offset,delta,roll,width)
        signal=flux*det.profile(primary,truth(delta))
        if kind in ('sky','mixed','stress','mimic') or (kind not in ('single','persistent') and k<2):
            signal+=flux/ratio*det.profile(sky,truth(delta))
        if kind in ('mixed','persistent'):
            signal+=flux/ratio*det.profile(fixed,truth(p.ZERO))
        if k>=2 and kind in ('independent','aligned','D_only','E_only','mismatch'):
            pos=sky-delta
            q=truth(p.ZERO)
            r=np.random.default_rng([seed,300+k])
            if kind=='aligned':
                pos=pos+v.rot(r.uniform(0,360))@[.3,0]
            if kind=='independent' or (kind=='D_only' and k!=3) or (kind=='E_only' and k!=4):
                pos=center+v.rot(r.uniform(0,360))@[r.uniform(2,9),0]
            if kind=='mismatch':
                q[:3]/=1.2
            signal+=flux/ratio*det.profile(pos,q)
        return det.crop(g.poisson(100+signal)+g.normal(900,n,signal.shape),delta)
    return info,truth,frame


def fit(job):
    folder,i=job
    path=folder/f'{i:04}.fit'
    if path.with_suffix('.sha').exists():
        p.read(path,path.with_suffix('.sha').read_text())
        return
    info,_,frame=scene(i,False)
    A,B=frame(0),frame(1)
    n,a=info['noise'],info['angle']
    data=dict(info=info)
    data['v2']=v.decide(v.old.v1.fit_ab(A,B,a,n),a,3.)
    for mode in ('matched','regional'):
        _,truth,_=scene(i,mode=='regional')
        stars=cal.stars(info['seed'],n,truth)
        q=np.median([r['q'] for r in stars],axis=0)
        ref=v.decide(v.old.fit_ab(A,B,a,n,q[:3],q[3]),a,q[3])
        data[mode]=dict(stars=stars,v22=ref)
    p.freeze_parameters(path.with_suffix('.ab'),data)
    C=frame(2)
    for mode in ('matched','regional'):
        x=data[mode]
        for m in ('global','local','idw'):
            q=cal.estimate(x['stars'],m,p.ZERO)['q']
            x[m]=v.abc(A,B,C,a,n,q,x['v22'])
        # At (0,0) bilinear and the two nearest weights coincide.
    sha=p.freeze_parameters(path,data)
    v.write(path.with_suffix('.sha'),sha.encode())


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(fit,((folder,i) for i in range(N))))

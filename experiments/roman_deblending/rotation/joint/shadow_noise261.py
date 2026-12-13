"""Conditional E-only shadow experiment on the original Fields 16 and 18.
Keep original fitted parameters, A-D pixels and thresholds. No re-optimization.
One hundred percent synthetic. Seeds pair variants and directions within draw.
"""
from pathlib import Path
from unittest.mock import patch
import csv, sys
import identity_v261 as ident
import motion_runner as r
from motion_runner import p, np, det, v, require
from compare_close import gains

PARENT='01aec96df8a79f983c140ebf6a74ff686e48d0cf1618ca08bfe567cdff2a3688'
N=200
SEED=150283000

def render(signal,delta,n,seed):
    gen=np.random.default_rng(seed)
    return det.crop(gen.poisson(100+signal)+gen.normal(900,n,signal.shape),delta)

def test_scores(E,record,D,delta,q,n):
    """E gains are linear in observed counts. Calibrate with noiseless images and verify."""
    fit=record['canonical']
    m=fit['template']
    pred=p.prediction(fit,m,delta,-90,q)
    z=np.array(fit['fits'][m]['p'])
    xy=z[5:7]+v.rot(-90)@z[7:9]-np.rint(delta)
    nulls=[p.prediction(fit,'single',delta,-90,q),
           p.prediction(fit,'fixed',delta,-90,q),
           p.prediction(record['opposite'],'fixed',delta,-90,q),
           p.prediction(fit,'single',delta,-90,q)]  # last entry replaced below
    require(m=='sky','unexpected original template')
    z[-1]=0.
    nulls[3]=v.old.model(np.r_[z[0],q[:3],fit['fits'][m]['p'][4]*(q[0]*q[1]*(q[3]-1))/(z[1]*z[2]*(fit['beta']-1)),z[5:7]+delta-np.rint(delta)],beta=q[3])
    nulls[3]+=v.old.model(np.r_[0,z[1:4],fit['fits'][m]['p'][-1],xy],beta=fit['beta'])
    scores=np.stack([np.sum(((E-zz)**2-(E-pred)**2)/(100+n*n+np.maximum(zz-1000,0)),axis=(-2,-1)) for zz in nulls])
    calls=(scores>10).all(axis=0)
    for t in (0,1,N):
        out,b,f=ident.evaluate(record,D,E[t],delta,q,n)
        require(np.allclose([b['E_single'],b['E_fixed'],f['E_fixed'],b['track']],scores[:,t],rtol=1.e-10,atol=1.e-8),'score mismatch')
        require(min(b['D_single'],b['D_fixed'],f['D_fixed'])>10 and out['stable']['T']==calls[t],'track mismatch')
    return scores,calls

def run(root,field):
    seals={name:h for h,name in (line.split() for line in (root/'SHA256SUMS').read_text().splitlines())}
    def load(ext):
        name=str(field)+ext
        return p.read(root/name,seals[name])
    d,raw,rec=load('.input'),load('.pixels'),load('_120.fit')
    info=d['meta']
    require(rec['input']==seals[str(field)+'.input'],'wrong ABC')
    with patch.object(r,'identity',return_value=(info['seed'],info['cell'])):
        m,truth,frame=r.scene(field,info['regime'],info['site'])
    kind='positive' if field==18 else 'bright_narrow'
    abc=np.stack([frame(kind,k)[0] for k in range(3)])
    D=frame(kind,3)[0]
    require(np.array_equal(abc,d['abc']) and np.array_equal(D,raw['D']),'A-D mismatch')
    for star in d['stars']:star['cov']=np.array(star['cov'])
    record=ident.prepare(rec['arms']['C']['fit'],ident.centroid(abc),info['angle'])
    require(record['anchor_status']=='anchored','centroid')
    origin=m['origin']
    initial=truth(origin)
    flux,n=m['flux'],m['noise']
    other=flux/m['ratio']
    for distance in ([4] if field==16 else [2,4,8]):
        for dr in det.DIRECTIONS:
            delta=det.shift(distance,dr)
            if np.any(np.abs(origin+delta)>[16,13]):continue
            estimated=r.estimate(d['stars'],origin+delta)['q']
            if distance==4:require(np.array_equal(estimated,d['grid'][dr]['q']),'different calibration')
            primary,sky,fixed,_=det.positions(m['center'],m['offset'],delta,-90,m['width'])
            for frac in ([.625,.75] if field==16 else [0]):
                original,aux=frame(kind,4,delta,frac)
                if distance==4:require(np.array_equal(original,raw[f'{dr}_{frac}']),'E mismatch')
                if field==16:
                    variants=['original','normal_width','normal_flux','normal_both','local_constant']
                else:
                    variants=['original','remove_fixed','remove_sky','local_constant']
                for label in variants:
                    constant=label=='local_constant'
                    q=np.asarray(d['center']['q']) if constant else estimated
                    optical=initial if constant else truth(origin+delta)
                    signal=flux*det.profile(primary,optical)
                    if field==16:
                        prof=initial if label in ('normal_width','normal_both') else aux['q']
                        power=other if label in ('normal_flux','normal_both') else aux['flux']
                        signal+=power*det.profile(aux['loc'],prof)
                    else:
                        if label!='remove_sky':signal+=other*det.profile(sky,optical)
                        if label!='remove_fixed':signal+=other*det.profile(fixed,initial)
                    if label=='original':
                        require(np.array_equal(original,render(signal,delta,n,[m['seed'],5])),'failed noise parity')
                    means=det.crop(1000+signal,delta)
                    E=np.stack([means]+[render(signal,delta,n,[SEED,field,k,5]) for k in range(N)])
                    scores,calls=test_scores(E,record,D,delta,q,n)
                    near=aux['loc'] if field==16 else fixed
                    yield dict(field=field,shift=distance,direction=dr,fraction=frac,variant=label,
                               gap_px=np.linalg.norm(near-sky),draws=N,track_calls=int(calls[1:].sum()),
                               mean_fixed_gain=scores[1,0],mean_track_gain=scores[3,0],
                               mean_single_gain=scores[0,0],fixed_fails=int(np.sum(scores[1,1:]<=10)),
                               track_fails=int(np.sum(scores[3,1:]<=10)),single_fails=int(np.sum(scores[0,1:]<=10)),
                               call_bits=''.join(str(int(x)) for x in calls[1:]))

if __name__=='__main__':
    root,out=map(Path,sys.argv[1:])
    require(r.digest_file(root/'SHA256SUMS')==PARENT,'wrong evidence')
    rows=[row for i in (16,18) for row in run(root,i)]
    require(len(rows)==164,'unexpected count')
    out.mkdir()
    with (out/'conditional.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),'rows',N*len(rows),'calls tested')

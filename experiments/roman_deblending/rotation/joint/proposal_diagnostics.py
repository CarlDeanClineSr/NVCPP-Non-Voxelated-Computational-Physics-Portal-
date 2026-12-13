"""V2.5 forensic analysis. Development positives only, no D/E scoring."""
import motion_runner as r
from motion_runner import v,p,np,det,cal
import json, csv, gzip, copy, sys
from pathlib import Path
from scipy.optimize import least_squares
from verify_motion_scores import spot
import pandas as pd

def inspect(root,out,i):
    prefix=root/f'{i:03}_regional_center'
    ch,fh,_=json.loads(prefix.with_suffix('.done').read_bytes())
    locked=p.read(prefix.with_suffix('.fit'),fh)
    stars=p.read(root/f'{i:03}_regional.cal',ch)
    info,truth,frame=r.scene(i,'regional','center',True)
    case=locked['cases']['positive']
    fit=case['fit']
    init=locked['starts'][case['start']]
    a,n=info['angle'],info['noise']
    ims=np.stack([frame('positive',k)[0] for k in range(3)])
    assert p.digest(ims.tobytes())==case['pixels'] and locked['cal_sha']==ch
    sd=np.sqrt(100+n*n+np.maximum(ims-1000,0))
    center,offset=info['center'],info['offset']
    q=truth([0,0])
    est=np.array(locked['center']['q'])
    widths=cal.optics(q)
    meas=cal.optics(est)
    angles=(0,a,-30)
    def patch(z):return det.crop(det.profile(z,q),[0,0])
    primary=patch(center)
    source=np.stack([patch(center+v.rot(t)@offset) for t in angles])
    flux=info['flux']/info['ratio']
    signal=source*flux
    # Expected SNR with nuisance light exactly known, no blind position search.
    bg=100+primary*info['flux']+n*n
    if info['positive']=='mixed':bg+=flux*patch(center+offset)
    def choice(f):return v.v2.decide(f,a)['sky']
    s=choice(fit)
    def refit(opt,start):
        f=v.abc(*ims,a,n,opt,start)
        assert all(m['ok'] for m in f['fits'].values())
        return choice(f)['status']
    seeded=copy.deepcopy(init)
    for key,m in seeded['fits'].items():
        m['p'][5:7]=center.tolist()
        if key!='single':m['p'][7:9]=offset.tolist()
    row=dict(id=i,scene=info['positive'],sep=info['gap'],roll=a,ratio=info['ratio'],noise=n,
        primary=info['flux'],flux=flux,status=s['status'],winner=v.v2.decide(fit,a)['winner'],
        reason=v.v2.decide(fit,a)['reason'],best_sky=s['model'],single_gain=s['delta']['single'],
        fixed_gain=s['delta']['fixed'],true_optics=refit(q,init),true_start=refit(est,seeded),
        fwhm=widths[0],estimated=meas[0],width_pct=100*(meas[0]/widths[0]-1),
        ellipticity_error=meas[1]-widths[1],angle_error=(meas[2]-widths[2]+90)%180-90,
        beta=q[3],beta_error=est[3]-q[3],ideal_snr=np.sqrt(np.sum(signal**2/(bg+signal))),
        overlap=np.mean([np.sum(z*primary)/np.linalg.norm(primary)/np.linalg.norm(z) for z in source]),
        peak_snr=(signal/np.sqrt(bg+signal)).max(),contrast=1/info['ratio'])
    arrays=dict(raw=ims,sd=sd,source=signal)
    for key,m in fit['fits'].items():
        z=np.array(m['p'])
        prediction=np.stack([v.image(z,key,t,beta=est[3]) for t in angles])
        resid=(ims-prediction)/sd
        assert abs((resid**2).sum()+(len(z)-3)*np.log(ims.size)-m['bic'])<1e-7
        arrays[key]=resid
        row[key+'_bic']=m['bic']
        row[key+'_calls']=m['calls']
        row[key+'_ok']=m['ok']
        row[key+'_bound']=str(m['boundary'])
    null=min(('single','fixed'),key=lambda k:row[k+'_bic'])
    template=signal/sd
    row['residual_projection']=(arrays[null]*template).sum()/np.linalg.norm(template)
    rms=[]
    for j,star in enumerate(stars):
        im=np.array(star['observed'])
        w=np.sqrt(100+n*n+np.maximum(im-1000,0))
        def residual(t):
            return ((v.old.model(np.r_[t[0],star['q'][:3],t[1:]],beta=star['q'][3])-im)/w).ravel()
        err=least_squares(residual,[1000,im.max()-1000,0,0],x_scale='jac')
        assert err.success
        rms.append(np.sqrt(np.mean(err.fun**2)))
        arrays['cal'+str(j)]=err.fun.reshape(im.shape)
        row['star_rms_'+str(j)]=rms[-1]
    assert np.allclose(locked['center']['weights'],[0,.5,0,0,.5,0])
    row['cal_rms']=(rms[1]+rms[4])/2
    np.savez_compressed(out/f'{i:03}.npz',**arrays)
    return row

def run(root,out):
    assert r.digest_file(root/'SHA256SUMS')=='fb08ded74e03b766156feb0c7a1476bcdaa56cd6383a728ca684c49b47364960'
    out.mkdir()
    d=pd.DataFrame([inspect(root,out,i) for i in range(108)])
    missed=d[d.status!='yes'].copy()
    assert len(missed)==15
    ok=d[d.status=='yes']
    matches=[]
    for i,x in missed.iterrows():
        pool=ok[ok.scene==x.scene]
        cost=sum((pool[k]!=x[k])*weight for k,weight in dict(sep=5,ratio=5,primary=3,noise=2,roll=2,beta=1).items())+abs(pool.fwhm-x.fwhm)
        matches.append(cost.idxmin())
    missed['comparison_id']=matches
    d.to_csv(out/'all.csv',index=False)
    missed.to_csv(out/'missed.csv',index=False)
    print(missed[['id','scene','sep','roll','ratio','primary','noise','status','winner','reason','single_gain','fixed_gain','true_optics','true_start','ideal_snr','residual_projection']].round(2).to_string(index=False))
    print(d.groupby('status')[['ideal_snr','overlap','cal_rms','peak_snr']].median())
    for key in ('true_optics','true_start'):
        print(pd.crosstab(d.status,d[key]))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

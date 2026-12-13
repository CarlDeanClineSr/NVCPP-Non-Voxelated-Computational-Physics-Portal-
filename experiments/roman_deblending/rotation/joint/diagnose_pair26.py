"""Read only the frozen V2.6 pilot. Isolate fixed-model assignment effects."""
from audit_v26 import read,r,p,j,v,det,np,Path
from swap_close import swap_fixed
from copy import deepcopy
import pandas as pd
import sys

def run(root,out):
    assert __debug__ and r.digest_file(root/'SHA256SUMS')=='157bb80fd0dceffcf19bd198c052f12bc6bed2d9b8b9326f5228b55258290c08'
    seals={name:h for h,name in (s.split() for s in (root/'SHA256SUMS').read_text().splitlines())}
    def load(name):
        assert r.digest_file(root/name)==seals[name]
        return read(root/name)
    assert r.digest_file(root/'scores.csv')==seals['scores.csv']
    scores=pd.read_csv(root/'scores.csv').query('limit==120')
    out.mkdir()
    trials=[]; rows=[]; summary=[]; maps={}
    for idx in ['00','15']:
        data=load(idx+'.input')
        raw=load(idx+'.pixels')
        rec=load(idx+'_120.fit')
        n=data['meta']['noise']
        fits={k:x['fit'] for k,x in rec['arms'].items()}
        ref,alt=fits['V25'],fits['A']
        for h,bank in enumerate(rec['bank']):
            for t,attempt in enumerate(bank):
                for m,z in attempt.items():
                    u=z['p']
                    trials.append(dict(field=idx,node=h,start=t,model=m,bic=z['bic'],ok=z['ok'],
                        calls=z['calls'],parameters=str(u),reversed=m=='fixed' and u[4]<u[9]))
        for k,f in fits.items():
            assert f['proposed'] and f['template']=='sky'
            u=np.array(f['fits']['sky']['p'])
            w=f['fits']['fixed']['p']
            original=np.array(ref['fits']['sky']['p'])
            s=rec['arms'][k]['indices']
            summary.append(dict(field=idx,arm=k,sky_start=s['sky'][0],fixed_start=s['fixed'][0],
                sky_shift=np.linalg.norm(u[5:7]+u[7:9]-original[5:7]-original[7:9]),
                sky_peak=u[9],moving_peak=w[4],stationary_peak=w[9],
                fixed_bic=f['fits']['fixed']['bic'],sky_bic=f['fits']['sky']['bic']))
        fits['flip_only']=swap_fixed(ref)
        fits['undo_flip']=swap_fixed(alt)
        for m in ref['fits']:
            tmp=deepcopy(ref)
            tmp['fits'][m]=alt['fits'][m]
            fits['replace_'+m]=tmp
        for k,f in fits.items():
            D=np.array(raw['D'])
            d=v.old.assess(f,D,90,n)
            for m in ('fixed','sky'):
                maps[idx+k+'D'+m]=D-v.old.predict(f,90,m)
            for key,im in raw.items():
                if key=='D':continue
                dr,frac=key.split('_')
                shift=det.shift(4,dr)
                q=np.array(data['grid'][dr]['q'])
                E=np.array(im)
                result=j.confirm(f,d,E,shift,q,n)
                if k in rec['arms']:
                    orig=scores.query('id==@number and arm==@k and direction==@dr and fraction==@value',
                        local_dict=dict(number=int(idx),k=k,dr=dr,value=float(frac))).iloc[0]
                    for name,val in dict(result,D_fixed=d['fixed'],D_single=d['single']).items():
                        assert np.isclose(orig[name],val)
                row=dict(field=idx,view=key,arm=k,D_fixed=d['fixed'],D_single=d['single'],**result)
                for m in ('fixed','sky','single'):
                    err=E-p.prediction(f,m,shift,-90,q)
                    row[m+'_rms']=np.sqrt(np.mean(err**2))
                    maps[idx+k+key+m]=err
                rows.append(row)
        for m in ('fixed','sky'):
            assert np.allclose(maps[idx+'V25D'+m],maps[idx+'flip_onlyD'+m])
    df=pd.DataFrame(rows)
    for rule in j.RULES:
        t=df.pivot(index=['field','view'],columns='arm',values=rule)
        for k in ['B','undo_flip','replace_single','replace_sky','replace_mixed']:
            assert (t[k]==t.V25).all(),(rule,k)
        for k in ['C','replace_fixed','flip_only']:
            assert (t[k]==t.A).all(),(rule,k)
    t=df.pivot(index=['field','view'],columns='arm',values='base')
    changed=df.set_index(['field','view']).loc[t.index[t.A!=t.V25]].reset_index()
    changed.to_csv(out/'changed.csv',index=False)
    df.to_csv(out/'views.csv',index=False)
    pd.DataFrame(summary).to_csv(out/'fits.csv',index=False)
    pd.DataFrame(trials).to_csv(out/'attempts.csv',index=False)
    np.savez_compressed(out/'residuals.npz',**maps)
    print(changed[changed.arm.isin(['V25','A'])][['field','view','arm','D_fixed','E_single','E_fixed','track','swapped','local','fixed_rms','sky_rms','T']].round(3).to_string(index=False))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

"""Reconstruct gains from sealed fit records, compare reruns and tabulate gates."""
import joint_v25 as j
import swap_close as alt
from pathlib import Path
import numpy as np
import sys
import pandas as pd
import lzma


def verify(folder,other,out):
    assert folder.resolve()!=other.resolve()
    out.mkdir()
    table=pd.read_csv(folder/'views.csv',float_precision='round_trip')
    assert len(table)==8064 and not table.duplicated(['id','kind','direction']).any()
    manifest=[]
    failures=[]
    count=0
    for path in [folder/'views.csv']+sorted(folder.glob('*.fit')):
        raw=path.read_bytes()
        assert raw==(other/path.name).read_bytes()
        manifest.append(f'{j.p.digest(raw)}  {path.name}')
    assert len(manifest)==253
    for i,group in table.groupby('id'):
        i=int(i)
        sha=group.sha.iloc[0]
        record=j.p.read(folder/f'{i:03}.fit',sha)
        assert group.sha.eq(sha).all() and (group.seed==j.SEED+i).all()
        assert len(record['stars'])==6 and set(record['cases'])==set(j.kinds(i))
        assert len(group)==(64 if 108<=i<216 else 8)
        for tag,fit in list(record['starts'].items())+[(k,c['fit']) for k,c in record['cases'].items()]:
            for m,result in fit['fits'].items():
                count+=1
                if not result['ok']:
                    failures.append([i,tag,m])
        for label,views in group.groupby('kind'):
            frac=int(label[6:])/100 if label.startswith('motion') else 0
            kind='aligned' if frac else label
            info,_,frame=j.scene(i,kind)
            case=record['cases'][kind]
            fit=case['fit']
            frames=np.stack([frame(k) for k in range(3)])
            assert case['pixels']==j.p.digest(frames.tobytes())
            assert case['start']==j.p.digest(frames[:2].tobytes())
            assert set(views.direction)==set(j.det.DIRECTIONS)
            D=frame(3)
            assert views.D_hash.eq(j.p.digest(D.tobytes())).all()
            d=j.v.old.assess(fit,D,90,info['noise'])
            swapped=alt.swap_fixed(fit)
            for r in views.itertuples():
                shift=j.det.shift(4,r.direction)
                E=frame(4,shift,frac)
                assert j.p.digest(E.tobytes())==r.E_hash
                q=j.cal.weights('bilinear',shift)@np.array([s['q'] for s in record['stars']])
                n=info['noise']
                e=j.p.confirm_E(fit,E,shift,q,n)
                passed=j.p.evaluate_decision(d,e)
                assert r.base==passed
                if fit['proposed']:
                    np.testing.assert_allclose([r.D_single,r.D_fixed,r.E_single,r.E_fixed],
                        [d['single'],d['fixed'],e['single'],e['fixed']],atol=1e-8)
                    s,t=alt.compare(fit,swapped,shift,q,E,n,r._asdict())
                    z=np.array(fit['fits'][fit['template']]['p'])
                    target=z[5:7]+shift-np.rint(shift)+j.v.rot(-90)@z[7:9]
                    pred=j.p.prediction(fit,fit['template'],shift,-90,q)
                    null=j.p.prediction(fit,'single',shift,-90,q)
                    w=(pred-null)*(2*E-pred-null)/(100+n*n+np.maximum(null-1000,0))
                    local=w[(j.v.old.X-target[0])**2+(j.v.old.Y-target[1])**2<=2.25].sum()
                    np.testing.assert_allclose([local,s,t],[r.local,r.swapped,r.track],atol=1e-8)
                for rule in j.RULES[1:]:
                    ok=passed and ('L' not in rule or r.local>0) and ('S' not in rule or r.swapped>10) and ('T' not in rule or r.track>10)
                    assert getattr(r,rule)==ok
    assert count==3744
    (out/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
    (out/'checks.txt').write_text(f'{len(manifest)} identical files, {len(table)} views, {count} fits, failures {failures}\n')
    with lzma.open(out/'views.csv.xz','wb') as stream:
        stream.write((folder/'views.csv').read_bytes())
    rows=[]
    for rule in j.RULES:
        df=table.copy()
        df['event']=df[rule] & (~df.kind.isin(['sky','mixed','stress']) | df.error.le(1))
        result=df.groupby(['direction','kind']).event.sum().unstack()
        result['positive']=result.sky+result.mixed
        result['passed']=(result.positive>=85)&(result.aligned<=5)&(result.independent<=1)&(result.persistent==0)
        result['rule']=rule
        rows.append(result.reset_index())
    directions=pd.concat(rows)
    directions.to_csv(out/'directions.csv',index=False)
    total=directions.groupby('rule').sum(numeric_only=True).loc[list(j.RULES)]
    total['mean_pass']=(total.positive>=674)&(total.aligned<=40)&(total.independent<=8)&(total.persistent==0)
    total.to_csv(out/'summary.csv')
    print(total.to_string(), failures)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    verify(*map(Path,sys.argv[1:]))

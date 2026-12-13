"""Per-direction gates, optical errors and field-cluster bootstrap."""
from fine_v24 import *
import sys


def gates(hits,aligned,unrelated,n):
    return (100*hits >= 78*108*n) & (aligned <= 5*n) & (unrelated <= n)


def summarize(folder):
    import pandas as pd
    data=pd.read_csv(folder/'decisions.csv')
    data['group']=data.kind.replace({'sky':'positive','mixed':'positive'})
    data['event']=np.where(data.group.isin(['positive','stress']),data.hit,data.call)
    g=['distance','method','direction']
    tab=data.groupby(g+['group']).event.sum().unstack()
    assert len(tab)==144
    tab['pass']=gates(tab.positive,tab.aligned,tab.independent,1)
    tab['recovery_pct']=100*tab.positive/108
    tab.reset_index().to_csv(folder/'directions.csv',index=False)
    # Use each base field only once per method, direction and distance for optics.
    unique=data.drop_duplicates(g+['id']).copy()
    assert len(unique)==36288
    for name in ('width','wing','orientation','ellipticity'):
        unique['abs_'+name]=unique[name].abs()
    optics=unique.groupby(g)[['abs_width','abs_wing','abs_orientation','abs_ellipticity',
                            'width_sd','wing_sd','orientation_sd','ellipticity_sd','Q']].median()
    optics.to_csv(folder/'optics.csv')
    rng=np.random.default_rng(137241000)
    # Each vector of weights resamples 108 scenes with replacement. Controls
    # share the same bootstrap draws. Directions stay clustered within scene.
    ctrl=rng.multinomial(108,np.ones(108)/108,size=10000)/108
    pos=rng.multinomial(108,np.ones(108)/108,size=10000)/108
    intervals=[]
    for (m,d,grp),z in data.groupby(['method','distance','group']):
        if grp=='stress':
            continue
        rates=z.groupby('id').event.mean().sort_index().to_numpy()
        scale=100 if grp=='positive' else 108
        samples=((pos if grp=='positive' else ctrl)@rates)*scale
        intervals.append([m,d,grp,rates.mean()*scale,*np.percentile(samples,[2.5,97.5])])
    pd.DataFrame(intervals,columns=['method','distance','group','estimate','lower','upper']).to_csv(
        folder/'intervals.csv',index=False)
    out=[]
    for (d,m),z in tab.groupby(level=[0,1]):
        t=z.sum()
        out.append(dict(distance=d,method=m,mean_pass=bool(gates(t.positive,t.aligned,t.independent,8)),
                        directions_pass=int(t['pass']),recovery_pct=t.positive/8/1.08,
                        min_hits=z.positive.min(),max_hits=z.positive.max(),
                        aligned=t.aligned/8,max_aligned=z.aligned.max(),independent=t.independent/8,
                        max_independent=z.independent.max(),persistent=t.persistent/8,mismatch=t.mismatch/8,
                        stress_hits=t.stress/8))
    pd.DataFrame(out).to_csv(folder/'summary.csv',index=False)
    for m in METHODS:
        print(m)
        for r in out:
            if r['method']==m:
                print(f"| {r['distance']:.2f} | {r['recovery_pct']:.2f}% | {r['aligned']:.3f} | "
                      f"{r['max_aligned']} | {r['independent']:.3f} | {r['mismatch']:.3f} | "
                      f"{r['directions_pass']}/8 | {'Yes' if r['mean_pass'] else 'No'} |")


if __name__=='__main__':
    summarize(Path(sys.argv[1]))

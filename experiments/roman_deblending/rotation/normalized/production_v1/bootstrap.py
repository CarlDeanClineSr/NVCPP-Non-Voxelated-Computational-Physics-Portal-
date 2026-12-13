import numpy as np,pandas as pd,itertools
from pathlib import Path
out=Path('results')
p=pd.read_csv(out/'predictions.csv')
p=p.sort_values(['block','seed','slot','truth'])
assert len(p)==324*60*10*2
y=p.correct.to_numpy()
o=p.query('slot<=6').copy()
err=lambda key: (o[key].to_numpy()-o.correct.to_numpy())**2
def field(z):
 return z.reshape(324,60,-1).mean(axis=-1)
primary=np.stack([field(err('F')-err(k)) for k in ['D','E']],axis=2)
matched=y.reshape(324,60,10,2)[:,:,6:,:].mean(axis=3)
v=np.concatenate([primary,matched],axis=-1)
g=pd.read_csv(out/'production_decisions.csv',usecols=['block','radius','fwhm','primary_e','ratio','noise_e','beta','major','minor']).groupby('block').first()
g['shape']=np.where(g.beta<3,'wings',np.where(g.major>g.minor,'ellipse','circle'))
keys=[];weights=[]
for key in ['radius','fwhm','primary_e','ratio','noise_e','shape']:
 for a,b in itertools.combinations(sorted(g[key].unique()),2):
  i=(g[key]==a).to_numpy()
  j=(g[key]==b).to_numpy()
  weights.append(i/i.sum()-j/j.sum());keys.append((key,a,b))
w=np.stack(weights)
def summarize(m):
 return np.concatenate([m[:,:,:2].mean(axis=1),(w@m[:,:,2:]).reshape(len(m),56)],axis=1)
point=summarize(v.mean(axis=1,keepdims=True).transpose(1,0,2))[0]
rng=np.random.default_rng(63000000)
rep=[]
for _ in range(100):
 indices=rng.integers(60,size=(50,324,60))
 means=v[np.arange(324)[None,:,None],indices,:].mean(axis=2)
 rep.append(summarize(means))
rep=np.vstack(rep)
bounds=np.quantile(rep[:,:2],[.0125,.9875],axis=0)
ci=pd.DataFrame(dict(contrast=['F-D','F-E'],difference=point[:2],low=bounds[0],high=bounds[1]))
ci.to_csv(out/'primary.csv',index=False)
print(ci)
crit=np.quantile(np.max(abs(rep[:,2:]-point[None,2:]),axis=1),.95)
rows=[]
for j,(k,a,b) in enumerate(keys):
 for t,R in enumerate([.25,.50,.75,1.]):
  delta=point[2+j*4+t]
  rows.append([k,a,b,R,delta,delta-crit,delta+crit,'outside' if abs(delta)-crit>.05 else 'inside' if abs(delta)+crit<.05 else 'unresolved'])
df=pd.DataFrame(rows,columns='factor level1 level2 R difference low high status'.split())
df.to_csv(out/'contrasts.csv',index=False)
print(crit,df.status.value_counts())
print(df.loc[df.difference.abs().groupby(df.factor).idxmax()])

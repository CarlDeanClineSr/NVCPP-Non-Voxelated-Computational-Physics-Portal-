import pandas as pd,numpy as np
from pathlib import Path
p=Path('results')
a=pd.read_csv(p/'production_decisions.csv',usecols=['slot','seed','truth','target','radius','fwhm','ratio','decision','primary_e','noise_e','beta','major','minor'])
f=pd.read_csv(p/'production_fields.csv',usecols=['seed','eligible'])
a=a.merge(f,on='seed',validate='many_to_one')
a['correct']=(a.truth==a.decision).astype(int)
a['conditional']=a.correct.where(a.eligible==1)
a['shape']=np.where(a.beta<3,'wings',np.where(a.major>a.minor,'ellipse','circle'))
b=a[(a.slot>=7)&(a.truth!='mixed')]
summary=pd.concat([b.groupby(['target',k]).agg(total=('correct','size'),reached=('eligible','sum'),success=('correct','sum'),correct=('correct','mean'),eligible=('eligible','mean'),conditional=('conditional','mean')).rename_axis(['R','level']).reset_index().assign(factor=k) for k in ['ratio','radius','fwhm','primary_e','noise_e','shape']])
summary.to_csv(p/'matched_breakdown.csv',index=False)
print(summary.query("R==.5 and factor=='ratio'").to_string(index=False))
o=pd.read_csv(p/'predictions.csv')
scores=[]
for arm,g in o.groupby('arm'):
 for key in ['null','A','B','C','D','E','F','G','direction','measured','meas_dir']:
  scores.append([arm,key,np.mean((g[key]-g.correct)**2)])
s=pd.DataFrame(scores,columns=['arm','model','brier']).pivot(index='model',columns='arm',values='brier')
s.to_csv(p/'models.csv')
assert np.allclose(pd.read_csv(p/'primary.csv').difference,[s.fixed.F-s.fixed.D,s.fixed.F-s.fixed.E])
for row in pd.read_csv(p/'contrasts.csv',dtype={'level1':str,'level2':str}).itertuples():
 t=summary[(summary.factor==row.factor)&(summary.R==row.R)].set_index('level').correct
 x,y=(v if row.factor=='shape' else float(v) for v in (row.level1,row.level2))
 assert abs(t[x]-t[y]-row.difference)<1e-10
print('All 56 contrasts reproduced by marginal grouping')
q=o.merge(a[a.slot>0][['seed','slot','truth','shape']],on=['seed','slot','truth'],validate='one_to_one')
for k in ['F','direction','measured','meas_dir']:
 q[k]=(q[k]-q.correct)**2
z=q.groupby(['arm','shape'])[['F','direction','measured','meas_dir']].mean()
print(z);z.to_csv(p/'width_scores.csv')
print(a.query('slot>0').groupby(['truth','decision']).size())

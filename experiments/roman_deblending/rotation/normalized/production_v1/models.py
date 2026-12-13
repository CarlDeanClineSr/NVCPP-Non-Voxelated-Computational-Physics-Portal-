"""Paired held-out prediction of correct classification. Run after extract.py."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
 os.environ[key]='1'
import numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import PolynomialFeatures,StandardScaler
from sklearn.metrics import roc_auc_score,roc_curve
from pathlib import Path
import sys,time
root=Path('results')
features=['angle_deg','displacement_px','R','R_direction','R_cal','R_cal_direction']
use=['block','seed','slot','truth','decision','fold','radius','fwhm','primary_e','noise_e','ratio','beta','major','minor']+features
d=pd.read_csv(root/'production_decisions.csv',usecols=use)
d=d[(d.truth!='mixed')&(d.slot>0)].reset_index(drop=True)
d['correct']=(d.truth==d.decision).astype(int)
d['arm']=np.where(d.slot<7,'fixed','matched')
d['logF']=np.log(d.primary_e)
d['logQ']=np.log(d.ratio)
d['crowd']=np.log(d.radius/d.fwhm)
d['logW']=np.log(d.fwhm)
d['wing']=(d.beta<3).astype(int)
d['ellipse']=(d.major>d.minor).astype(int)
d['circle']=1-d.wing-d.ellipse
ctx=['logF','logQ','noise_e','circle','ellipse','wing']
spec={'null':[],'A':['angle_deg'],'B':['displacement_px'],'C':['R'],'D':['angle_deg']+ctx,'E':['displacement_px']+ctx,'F':['R']+ctx,'G':['R','crowd','logW','angle_deg']+ctx,'direction':['R_direction']+ctx,'measured':['R_cal']+ctx,'meas_dir':['R_cal_direction']+ctx}
def estimate(name):
 start=time.time()
 cols=spec[name]
 pred=np.full(len(d),np.nan)
 log=[]
 # For block-constant predictors sum binomial counts without changing log likelihood.
 common=name in ('A','B','C','D','E','F','G')
 for label in ['fixed','sky']:
  for k in range(3):
   mask=(d.truth==label)&d[cols].notna().all(axis=1)
   train=mask&(d.fold!=k)&(d.slot<7)
   test=mask&(d.fold==k)
   assert train.sum()==77760 or name in ('measured','meas_dir')
   if not cols:
    pred[test]=d.loc[train,'correct'].mean()
    continue
   tr=d.loc[train,cols+['correct','block','slot']]
   te=d.loc[test,cols]
   if common:
    grouped=tr.groupby(['block','slot'],sort=False)
    x=grouped[cols].first().to_numpy()
    successes=grouped.correct.sum().to_numpy()
    counts=grouped.size().to_numpy()
    weights=np.r_[counts-successes,successes]
    y=np.repeat([0,1],len(x))
   else:
    x=tr[cols].to_numpy()
    y=tr.correct.to_numpy()
    weights=None
   poly=PolynomialFeatures(3,include_bias=False)
   scale=StandardScaler()
   X=scale.fit_transform(poly.fit_transform(x))
   if common:
    assert (counts==60).all()
    X=np.vstack([X,X])
   m=LogisticRegression(C=1,solver='newton-cholesky',tol=1e-8,max_iter=150)
   m.fit(X,y,sample_weight=weights)
   assert m.n_iter_[0]<150
   pred[test]=m.predict_proba(scale.transform(poly.transform(te.to_numpy())))[:,1]
   log.append([name,label,k,len(tr),len(te),m.n_iter_[0]])
 np.save(root/f'pred_{name}.npy',pred)
 pd.DataFrame(log,columns=['model','truth','fold','training','testing','iterations']).to_csv(root/f'fit_{name}.csv',index=False)
 print(name,round(time.time()-start,1),flush=True)

def report():
 o=d[['seed','block','fold','slot','truth','arm','correct']].copy()
 scores=[];cal=[];curves=[]
 for name in spec:
  o[name]=np.load(root/f'pred_{name}.npy')
 assert not o.isna().any().any(), 'use common calibration subset if failed fits'
 o.to_csv(root/'predictions.csv',index=False)
 for (arm,label),g in o.groupby(['arm','truth']):
  y=g.correct.to_numpy()
  for name in spec:
   p=g[name].to_numpy()
   for k in [-1,0,1,2]:
    a=np.ones(len(g),bool) if k==-1 else g.fold.to_numpy()==k
    scores.append([arm,label,name,k,sum(a),np.mean((p[a]-y[a])**2),roc_auc_score(y[a],p[a])])
   fpr,tpr,_=roc_curve(y,p)
   for f in np.linspace(0,1,201):
    curves.append([arm,label,name,f,np.interp(f,fpr,tpr)])
   for j in range(10):
    a=np.minimum((p*10).astype(int),9)==j
    if a.any():cal.append([arm,label,name,j,sum(a),p[a].mean(),y[a].mean()])
 for name,rows,columns in [('scores',scores,'arm truth model fold n brier auc'),('calibration',cal,'arm truth model bin n predicted observed'),('roc',curves,'arm truth model fpr tpr')]:
  pd.DataFrame(rows,columns=columns.split()).to_csv(root/(name+'.csv'),index=False)
 pd.concat([pd.read_csv(root/f'fit_{name}.csv') for name in spec]).to_csv(root/'fits.csv',index=False)

if __name__=='__main__':
 if 'report' in sys.argv: report()
 else:
  for name in (sys.argv[1:] or spec): estimate(name)

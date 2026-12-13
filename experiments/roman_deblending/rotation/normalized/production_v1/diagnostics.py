from pathlib import Path
import numpy as np,pandas as pd
root=Path('results')
d=pd.read_csv(root/'production_decisions.csv',usecols=['block','seed','slot','truth','decision','R','R_cal','R_direction','R_cal_direction','ratio','radius','primary_e','noise_e','beta','major','minor','fwhm','target','angle_deg','displacement_px'])
f=pd.read_csv(root/'production_fields.csv')
control=pd.read_csv(root/'controls_decisions.csv')
print('Controls',control.decision.value_counts())
control.groupby(['primary_e','beta','major','noise_e','decision']).size().to_csv(root/'controls_summary.csv')
d['shape']=np.where(d.beta<3,'wings',np.where(d.major>d.minor,'ellipse','circle'))
d=d.merge(f[['seed','eligible','fit_ok','cal_width','cal_bound','cal_status']],on='seed',validate='many_to_one')
d['correct']=(d.truth==d.decision).astype(float)
d['abstain']=(d.decision=='uncertain').astype(float)
d['error']=1-d.correct-d.abstain
d['conditional']=d.correct.where(d.eligible==1)
d['false_sky']=d.decision.isin(['sky','mixed']).astype(float).where(d.truth=='fixed')
d['arm']=np.select([d.slot==0,d.slot<7],['zero','fixed'],default='matched')
d['bias']=d.cal_width/d.fwhm-1
d['rbias']=d.R_cal/d.R-1
a=d.query("slot==1 and truth=='sky'")
print('width',a.groupby('shape')[['bias','rbias','cal_bound','fit_ok','eligible']].median())
a.groupby('shape')[['bias','rbias']].describe().to_csv(root/'width.csv')
print('flags',a[['fit_ok','eligible','cal_bound']].sum())
metrics=['correct','conditional','abstain','error','false_sky','eligible']
for name,cols in [('by_class',['arm','truth']),('by_slot',['slot','truth']),('by_shape',['arm','shape','truth']),('cell',['block','slot','truth']),('matched_by_radius',['target','radius','truth'])]:
 g=d.groupby(cols)[metrics].mean()
 g.to_csv(root/(name+'.csv'))
 if name in ['by_class','matched_by_radius']: print(g.round(4))
d.groupby(['slot','truth','decision']).size().to_csv(root/'confusion.csv')
c=d[(d.arm=='matched')&(d.truth!='mixed')]
for k in ['radius','ratio','shape','primary_e','noise_e','fwhm']:
 print(c.groupby(['target',k]).correct.mean().unstack().round(3))
c.groupby(['target','radius','fwhm','primary_e','ratio','noise_e','shape'])[metrics].mean().to_csv(root/'stratified.csv')
d['rbin']=pd.cut(d.R,[-.01,0,.15,.3,.45,.6,.75,.9,1.05,1.2,1.5,2,3,6])
d.query("slot<7").groupby(['rbin','truth'],observed=True)[metrics].mean().to_csv(root/'by_R.csv')

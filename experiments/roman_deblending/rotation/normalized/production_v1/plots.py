import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd,numpy as np
from pathlib import Path
from matplotlib.ticker import PercentFormatter
p=Path('results')
colors=['#126483','#C96224','#397456']
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#aabbc2','axes.titleweight':'bold','font.size':10,'axes.axisbelow':True})
def save(fig,name):
 fig.savefig(p/(name+'.png'),dpi=155,bbox_inches='tight',pad_inches=.2)
 plt.close(fig)
def axes_style(ax):
 ax.grid(axis='y',alpha=.25)
 ax.tick_params(axis='both',length=0,pad=6)
 ax.yaxis.set_major_formatter(PercentFormatter(1))
fig,axs=plt.subplots(1,3,figsize=(12,4),layout='constrained')
d=pd.read_csv(p/'stratified.csv')
for ax,key,title in zip(axs,['radius','fwhm','ratio'],['Separation in pixels','Optical width in pixels','Brightness ratio']):
 for (k,t),col in zip(d.groupby(key),colors):
  a=t.groupby('target').correct.mean()
  ax.plot(a.index,a.values,marker='o',lw=2.4,color=col,label=f'{k}:1' if key=='ratio' else str(k))
 ax.set(ylim=(0,1),xticks=[.25,.5,.75,1],title=title,xlabel='Displacement / FWHM')
 axes_style(ax);ax.legend(frameon=False,loc='upper left',ncol=3,fontsize=9,columnspacing=.8,handlelength=1)
fig.suptitle('At the same normalized displacement, do success rates agree?',fontsize=15,weight='bold')
axs[0].set_ylabel('Correct decisions, fixed and sky')
save(fig,'matched')
t=pd.read_csv(p/'production_decisions.csv',usecols=['truth','decision','slot','angle_deg','displacement_px','R','radius'])
t=t[t.slot<7].copy()
t['correct']=t.truth==t.decision
fig,axs=plt.subplots(1,3,figsize=(12,4),layout='constrained')
for ax,k,label in zip(axs,['angle_deg','displacement_px','R'],['Rotation in degrees','Movement in pixels','Movement / FWHM']):
 for (truth,g),col in zip(t.groupby('truth'),colors):
  bins=g[k] if k=='angle_deg' else pd.cut(g[k],np.r_[-.01,0,np.geomspace(g.loc[g[k]>0,k].min()*.999,g[k].max()*1.001,14)])
  m=g.groupby(bins,observed=True).agg(x=(k,'mean'),y=('correct','mean'))
  ax.plot(m.x,m.y,'o-',ms=4,color=col,label=truth)
 axes_style(ax);ax.set(ylim=(0,1),xlabel=label)
axs[0].legend(frameon=False)
axs[0].set_ylabel('Correct decisions')
fig.suptitle('Fixed-angle sweep including the zero-roll control',fontsize=14,weight='bold')
save(fig,'curves')
c=pd.read_csv(p/'contrasts.csv')
a=c.difference.to_numpy().reshape(-1,4)
fig,ax=plt.subplots(figsize=(8,6.7),layout='constrained')
im=ax.imshow(100*a,cmap='RdBu',vmin=-50,vmax=50,aspect='auto')
ax.set_yticks(range(len(a)),[f'{r.factor}   {r.level1} vs {r.level2}' for r in c.iloc[::4].itertuples()])
ax.set_xticks(range(4),['0.25','0.50','0.75','1.00'])
ax.set_xlabel('Displacement / FWHM')
for (i,j),v in np.ndenumerate(a):
 ax.text(j,i,f'{100*v:+.1f}',ha='center',va='center',color='white' if abs(v)>.29 else '#132330')
ax.set_title('Matched contrasts in percentage points (first minus second)')
save(fig,'contrasts')
fig,axs=plt.subplots(1,2,figsize=(10,4.3),layout='constrained')
for ax,file,x,y,title in zip(axs,['calibration','roc'],['predicted','fpr'],['observed','tpr'],['Calibration','ROC for predicting a correct decision']):
 d=pd.read_csv(p/(file+'.csv'))
 ax.plot([0,1],[0,1],ls='--',color='#aaaaaa')
 for k,col in zip(['D','E','F','G'],colors+['#703396']):
  g=d[(d.arm=='fixed')&(d.model==k)&(d.truth=='sky')]
  ax.plot(g[x],g[y],color=col,label=k,marker='.' if file=='calibration' else None)
 ax.set(xlabel=x,ylabel=y,title=title);ax.legend(frameon=False)
fig.suptitle('Sky class, withheld positive fixed angles',weight='bold')
save(fig,'calibration')

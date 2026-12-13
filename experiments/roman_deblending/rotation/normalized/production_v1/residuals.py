import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d=pd.read_csv('results/predictions.csv')
fig,ax=plt.subplots(1,2,figsize=(10,3.7),layout='constrained')
for a,(arm,g) in zip(ax,d.groupby('arm')):
 for model,col in zip('DEFG',['#126483','#c96224','#397456','#703396']):
  a.hist(g.correct-g[model],bins=np.linspace(-1,1,51),density=True,histtype='step',label=model,color=col)
 a.set(title=arm,xlabel='Correct (0 or 1) minus predicted probability',ylabel='Density',yscale='log')
 a.legend()
fig.savefig('results/residuals.png',dpi=150)

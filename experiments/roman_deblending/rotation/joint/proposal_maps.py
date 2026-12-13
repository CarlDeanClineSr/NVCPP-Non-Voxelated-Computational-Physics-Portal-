"""Plot observed stamps and observed-minus-model residuals in local noise units."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

def render(root,row):
    fig,ax=plt.subplots(6,5,figsize=(10,12))
    for k,idx in enumerate((row.id,row.comparison_id)):
        data=np.load(root/f'{idx:03}.npz')
        for j in range(3):
            for col,key in enumerate(('raw','single','fixed','sky','mixed')):
                panel=ax[3*k+j,col]
                raw=key=='raw'
                panel.imshow(data[key][j],origin='lower',interpolation='nearest',
                             cmap='inferno' if raw else 'RdBu_r',
                             vmin=960 if raw else -4,vmax=1350 if raw else 4)
                panel.set_xticks([])
                panel.set_yticks([])
                if col==0: panel.set_ylabel(f"{idx:03}   {'ABC'[j]}",rotation=0,labelpad=24)
                if j==0: panel.set_title(key.capitalize())
    fig.suptitle(f'Field {row.id:03}   /   {row.status}      •      Comparison {row.comparison_id:03}   /   proposed',fontsize=16)
    fig.text(.5,.022,'Raw counts clipped to 960–1350     |     Residuals in noise units     •     blue −4     white 0     red +4',ha='center')
    fig.subplots_adjust(top=.92,bottom=.055,hspace=.23,wspace=.05)
    fig.savefig(root/f'pair_{row.id:03}.png',dpi=110)
    plt.close(fig)

if __name__=='__main__':
    root=Path(sys.argv[1])
    for row in pd.read_csv(root/'missed.csv').itertuples():render(root,row)

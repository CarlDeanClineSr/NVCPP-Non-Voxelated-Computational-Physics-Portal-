"""Optional figure. Requires matplotlib and pandas. Input is directions.csv."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from pathlib import Path
import sys


def plot(folder):
    df=pd.read_csv(folder/'directions.csv')
    df['hits']=(df.sky_v24+df.mixed_v24)/2.16
    df['width_pct']=100*df.width
    for k in ('aligned','independent'):
        df[k+'_pct']=df[k+'_v24']/1.08
    ticks=['0','0.5','1','2','4','8','12']
    colors=['#435970','#bd6321','#2470b8','#087758']
    methods=['global','local','idw','bilinear']
    for mode in ('matched','regional'):
        sub=df[df['mode']==mode]
        fig,axes=plt.subplots(2,2,figsize=(12,8))
        fig.subplots_adjust(top=.79,bottom=.15,hspace=.45,wspace=.24)
        fig.text(.08,.935,f'NVCPP    /    V2.4    /    {mode.upper()} OPTICS',fontsize=11,color='#087758')
        fig.text(.08,.875,'What changes when the fifth image moves?',fontsize=22,weight='bold',color='#193349')
        for ax,k,title in zip(axes.flat,['hits','aligned_pct','independent_pct','width_pct'],
                ['Companions recovered (%)','Near-aligned ghosts confirmed (%)','Unrelated ghosts confirmed (%)','Median absolute width error (%)']):
            for m,color,mark in zip(methods,colors,'os^D'):
                avg=sub[sub.method==m].groupby('distance')[k].mean()
                ax.plot(np.arange(7),avg.to_numpy(),color=color,marker=mark,ms=5,lw=1.8,label=m)
            ax.set_xticks(range(7),ticks)
            ax.set_title(title,loc='left',fontsize=12,weight='bold')
            ax.grid(axis='y',alpha=.22)
            ax.spines[['top','right']].set_visible(False)
            if k in ('hits','width_pct'):
                ax.axhline(80 if k=='hits' else 1,color='#555555',lw=.9,ls='--')
            if k!='hits':
                ax.set_ylim(bottom=0,top=max(.1,ax.get_ylim()[1]))
        fig.legend(axes[0,0].lines[:4],['Global','Nearest two','Inverse distance','Bilinear'],ncol=4,loc='upper left',bbox_to_anchor=(.40,.974),frameon=False)
        fig.text(.5,.075,'Detector displacement in pixels  •  equally spaced categories',ha='center',size=11)
        fig.text(.5,.027,'Means over eight directions on the same fields. Dashed lines mark targets. 216 positives and 108 fields per ghost type.',ha='center',size=10)
        fig.savefig(folder/(mode+'.png'),dpi=145)
        plt.close(fig)


if __name__=='__main__':
    plot(Path(sys.argv[1]))

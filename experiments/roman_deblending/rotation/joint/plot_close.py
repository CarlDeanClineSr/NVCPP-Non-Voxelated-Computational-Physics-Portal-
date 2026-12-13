"""Plot the gap response of the selected fields with resampled noise."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd


def plot():
    out = Path('close_results')
    out.mkdir(exist_ok=True)
    data = pd.read_csv('close_reps/checked.csv')
    original = pd.read_csv('close_first/views.csv')
    a = data[data.sweep==1]
    b = original[original.sweep==1]
    counts = a.groupby(['id','gap']).call.sum().unstack()
    assert (a.groupby(['id','gap']).size()==256).all()
    counts.to_csv(out/'by_field.csv')
    a.groupby(['gap','direction'])[['call','track']].sum().to_csv(out/'by_direction.csv')
    summary = a.groupby('gap')[['call','track','D_pass','proposed']].sum()
    summary['views'] = a.groupby('gap').size()
    summary['original_noise_calls'] = b.groupby('gap').call.sum()
    summary['original_noise_views'] = b.groupby('gap').size()
    summary['repeat_E_hits'] = b.groupby('gap').repeat_hits.sum()
    summary['repeat_E_views'] = b.groupby('gap').trials.sum()
    summary.to_csv(out/'by_gap.csv')
    fig = plt.figure(figsize=(11.6,6.6),facecolor='white')
    ink, blue, green, muted, rust = '#142e43','#20568c','#08786d','#49657b','#ac4b1d'
    fig.text(.055,.937,'NVCPP     /     V2.4      •      12 SELECTED SYNTHETIC CONTROLS',size=10,weight='bold',color=green)
    fig.text(.055,.867,'Close artifacts can pass the five-exposure check',size=21,color=ink,weight='bold')
    fig.text(.055,.813,'Each replay shifts exposure E by 4 pixels. Only the initial separation varies along the horizontal axis.',size=11,color=muted)
    ax = fig.add_axes([.084,.235,.457,.455])
    ax.set_title('False confirmations per 100 views',loc='left',pad=17,fontsize=13,color=ink,weight='bold')
    for y,color,fmt,label in [(100*summary.call/summary.views,blue,'o-','V2.4 with fresh noise'),
                              (100*summary.original_noise_calls/summary.original_noise_views,rust,'s--','Original noise seeds'),
                              (100*summary.track/summary.views,green,'D-','Fresh noise with extra track check')]:
        ax.plot(summary.index,y,fmt,color=color,lw=2,ms=6,label=label)
    ax.set_xticks(summary.index)
    ax.set_ylim(-1,22)
    ax.set_yticks(range(0,21,5),[f'{t}%' for t in range(0,21,5)])
    ax.set_xlabel('Apparent separation from primary (px)',color=ink,labelpad=8)
    ax.grid(axis='y',color='#dae4eb')
    ax.tick_params(axis='both',colors=muted,length=0,pad=6)
    ax.spines[:].set_visible(False)
    ax.legend(loc='upper left',bbox_to_anchor=(-.065,-.245),ncol=2,fontsize=9,labelcolor=ink,frameon=False)
    ax = fig.add_axes([.635,.158,.317,.545])
    ax.set_title('False calls per 256 views',loc='left',fontsize=13,pad=10,color=ink,weight='bold')
    cmap=LinearSegmentedColormap.from_list('count',['#f3f7fa','#8ecfc6','#00766e','#123e52'])
    ax.imshow(counts,aspect='auto',cmap=cmap,vmin=0,vmax=90)
    for r,c in np.ndindex(counts.shape):
        ax.text(c,r,str(counts.iloc[r,c]),ha='center',va='center',fontsize=10,
                color=ink if counts.iloc[r,c]<46 else 'white',weight='bold')
    ax.set_yticks(range(len(counts)),counts.index)
    ax.set_xticks(range(5),counts.columns)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=7,labelcolor=ink)
    ax.set_xlabel('Separation (px)',color=ink)
    ax.set_ylabel('Field ID',color=ink)
    fig.text(.055,.027,'Fresh noise uses 32 draws per field and eight directions per draw. The right panel shows unchanged V2.4 with fresh noise.',size=9.5,color=muted)
    fig.savefig(out/'response.png',dpi=165)
    plt.close(fig)


if __name__=='__main__':
    plot()

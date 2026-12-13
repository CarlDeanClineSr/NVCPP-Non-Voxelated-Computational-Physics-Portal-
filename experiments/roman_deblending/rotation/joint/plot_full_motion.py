"""Center / regional diagnostics from the frozen full development sweep."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
from plan_motion import DIRECTIONS, FAMILIES, START

FRACTIONS = (0., .25, .375, .5, .625, .75, 1.)
INK, MUTED, BLUE, TEAL, RUST = '#132e43', '#4a6579', '#26558e', '#00756a', '#b65220'


def subset(source):
    cols = ['site','regime','id','seed','arm','kind','direction','shift','fraction',
            'nominal_gap','base','T']
    chunks = pd.read_csv(source/'views.csv',usecols=cols,chunksize=60_000)
    data = pd.concat([x[(x.site=='center') & (x.regime=='regional') &
                        x.kind.isin(FAMILIES)] for x in chunks],ignore_index=True)
    expected = [('primary',k,f) for k in FAMILIES for f in FRACTIONS]
    expected += [('offset','jitter',f) for f in (0., .25, .5)]
    keys = ['arm','kind','fraction','id','direction']
    if (set(map(tuple,data[keys[:3]].values)) != set(expected)
            or len(data) != 38*864 or data.duplicated(keys).any()
            or set(data.id) != set(range(108,216)) or set(data.direction) != set(DIRECTIONS)
            or not data.seed.eq(data.id+START).all()
            or not data['shift'].eq(np.where(data.arm=='primary',4,2)).all()
            or not data.nominal_gap.eq((1-data.fraction)*data['shift']).all()
            or not data[['base','T']].isin([0,1]).all().all()
            or (data['T']>data.base).any()):
        raise ValueError('Unexpected center/regional artifact views')
    return data


def rates(views):
    # Same 10,000 control draws as motion_stats.py, keeping all directions together.
    rng = np.random.default_rng(150265000)
    weights = rng.multinomial(108,np.full(108,1/108),size=(2,10_000))[1]
    matrix = views.groupby(['fraction','id'])[['base','T']].mean().unstack('id')
    matrix = matrix.reindex(FRACTIONS)
    for rule in ('base','T'):
        values = matrix[rule].to_numpy()*100
        samples = (values @ weights.T)/108
        yield rule, values.mean(axis=1), *np.percentile(samples,[2.5,97.5],axis=1)


def plot(source, out):
    data = subset(source)
    primary = data[data.arm.eq('primary')]
    views = primary[primary.kind.eq('jitter')]
    fig = plt.figure(figsize=(13.6,10.4),facecolor='white')
    fig.text(.058,.95,'NVCPP    /    JOINT FITTING V2.5     •     SYNTHETIC DEVELOPMENT FIELDS',
             weight='bold',fontsize=10,color=TEAL)
    fig.text(.058,.897,'How often does a moving artifact pass confirmation?',
             weight='bold',fontsize=22,color=INK)
    fig.text(.058,.856,'Detector center   /   Regional optics   /   108 control fields × 8 directions = 864 paired views per condition',
             color=MUTED,fontsize=12)
    a = fig.add_axes([.077,.536,.375,.207])
    b = fig.add_axes([.555,.536,.338,.207])
    c = fig.add_axes([.077,.152,.375,.220])
    d = fig.add_axes([.555,.152,.386,.200])
    def heading(ax, tag, title):
        loc=ax.get_position()
        y=.795 if tag in 'AB' else .425
        fig.text(loc.x0,y,tag,weight='bold',color=TEAL,fontsize=13)
        fig.text(loc.x0+.024,y,title,color=INK,weight='bold',fontsize=13)
    heading(a,'A','Jittered artifacts at a 4 px shift')
    heading(b,'B','Track check by artifact family at 4 px')
    heading(c,'C','Track false calls by direction, out of 108')
    heading(d,'D','Same gap, different shifts')
    axis=np.asarray(FRACTIONS)*100
    ticks=[f'{x:g}%' for x in axis]
    for ax in (a,b):
        ax.set_ylim(-3,101)
        ax.set_xlim(-2.5,102.5)
        ax.set_xticks(axis,ticks)
        ax.set_xlabel('Fraction of the detector shift followed',color=INK,labelpad=9)
        ax.set_yticks(range(0,101,25),[f'{i}%' for i in range(0,101,25)])
        ax.set_ylabel('False confirmations',color=MUTED,labelpad=7)
        ax.grid(axis='y',color='#dce5ed')
    for ax in (a,b,c,d):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=6,colors=MUTED,labelsize=9.5)
        ax.set_axisbelow(True)
    for key,mean,low,high in rates(views):
        color,label,style = ((BLUE,'V2.4','o-') if key=='base' else
                             (TEAL,'V2.5 track check','s-'))
        a.fill_between(axis,low,high,color=color,alpha=.14,lw=0)
        a.plot(axis,mean,style,lw=2.2,ms=5.8,color=color,label=label)
    a.legend(ncol=2,frameon=False,bbox_to_anchor=(0,1.002),loc='lower left',
             fontsize=10,borderaxespad=0,labelcolor=INK)
    colors = [('bright_narrow','Bright, narrow',RUST,'^-'),('jitter','Jittered',TEAL,'s-'),
              ('elongated','Elongated',BLUE,'o--'),('partial_roll','Partial roll','#70468e','D-'),
              ('faint_wide','Faint, wide','#6c6733','v--')]
    for kind,label,color,style in colors:
        y = primary[primary.kind.eq(kind)].groupby('fraction')['T'].mean().reindex(FRACTIONS)*100
        b.plot(axis,y,style,color=color,lw=1.9,ms=5)
        adj = {'jitter':2,'elongated':-2,'partial_roll':1,'faint_wide':-1}.get(kind,0)
        b.text(104,y.iloc[-1]+adj,label,va='center',color=color,size=9,weight='bold')
    grid = views.groupby(['direction','fraction'])['T'].sum().unstack().loc[list(DIRECTIONS),list(FRACTIONS)]
    cmap=LinearSegmentedColormap.from_list('calls',['#edf3f6','#9bcdc8','#0b736e','#14394f'])
    c.imshow(grid,aspect='auto',vmin=0,vmax=108,cmap=cmap)
    c.set_xticks(range(len(axis)),ticks)
    c.set_yticks(range(8),DIRECTIONS)
    c.set_xlabel('Fraction followed by jittered artifacts at 4 px',color=INK,labelpad=9)
    for (i,k),n in np.ndenumerate(grid.to_numpy()):
        high = axis[k] == 37.5 and n > 5
        c.text(k,i,str(n),ha='center',va='center',color='white' if n>=55 else INK,
               fontsize=10,weight='bold' if high else 'normal')
    fig.text(.077,.389,'Bold numbers flag counts above five in the 37.5% column.',
             color=MUTED,size=9.5)
    fig.text(.555,.389,'Track check on jittered artifacts. Gaps exclude the 0.3 px jitter.',
             color=MUTED,size=9.5)
    gaps=[2.,1.5,1.]
    for arm,color,offset,label in [('offset',BLUE,-.175,'2 px shift'),('primary',TEAL,.175,'4 px shift')]:
        part=data[data.kind.eq('jitter') & data.arm.eq(arm)]
        vals=part.groupby('nominal_gap')['T'].sum().loc[gaps]
        bars=d.bar(np.arange(3)+offset,vals,width=.33,color=color,label=label)
        d.bar_label(bars,fontsize=10,color=INK,padding=3,weight='bold')
    d.legend(ncol=2,frameon=False,fontsize=9.5,loc='upper left',labelcolor=INK)
    d.set_ylim(0,864)
    d.set_xticks(range(3),['2 px','1.5 px','1 px'])
    d.set_yticks([0,216,432,648,864])
    d.set_ylabel('False calls out of 864',color=MUTED,labelpad=7)
    d.grid(axis='y',color='#dce5ed')
    d.set_xlabel('Nominal gap from predicted sky position',color=INK,labelpad=9)
    fig.text(.058,.059,'A   Bands show pointwise 95% intervals from 10,000 field bootstrap draws. All eight views stay together. Lines join tested settings.',
             color=MUTED,fontsize=10)
    fig.text(.058,.032,'D   A 1 px gap corresponds to 50% motion at a 2 px shift and 75% motion at a 4 px shift. The same synthetic fields contribute to both.',
             color=MUTED,fontsize=10)
    out.mkdir(exist_ok=True)
    fig.savefig(out/'motion_full.png',dpi=150,facecolor='white')
    plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    plot(args.source,args.out)

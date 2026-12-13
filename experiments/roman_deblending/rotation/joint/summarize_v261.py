"""Derive paired pilot tables without pooling the historical examples."""
import sys
from pathlib import Path
import pandas as pd

RULES=['base','L','S','T','LS','LT','ST','LST']

def summarize(src,out):
    data=pd.read_csv(src/'decisions.csv')
    out.mkdir()
    summary=[]
    for (cohort,limit,arm),group in data.groupby(['cohort','limit','arm']):
        for rule in RULES:
            pos=group.kind=='positive'
            hit=pos&(group.error<=1)
            def total(key,mask):return group.loc[mask,key+'_'+rule].sum()
            old=group['old_'+rule]
            new=group['stable_'+rule]
            exchange=group['swapped_stable_'+rule]
            assert (new==exchange).all() and (new<=old).all()
            summary.append(dict(cohort=cohort,limit=limit,arm=arm,rule=rule,positive=pos.sum(),
                controls=(~pos).sum(),original_hits=total('old',hit),original_false=total('old',~pos),
                centroid_hits=total('anchor',hit),centroid_false=total('anchor',~pos),
                stable_hits=total('stable',hit),stable_false=total('stable',~pos),
                original_label_changes=(group['exchanged_'+rule]!=old).sum(),
                stable_label_changes=(exchange!=new).sum(),differ_from_centroid=(group['anchor_'+rule]!=new).sum()))
    pd.DataFrame(summary).to_csv(out/'counts.csv',index=False)
    focus=data[(data.limit==120)&(data.arm=='C')]
    focus[focus.old_T!=focus.stable_T].to_csv(out/'changed_track.csv',index=False)
    fields=focus.groupby(['cohort','id','seed','scene','status','anchor_status']).agg(
        reversed_fixed=('reversed','first'),bright_distance=('bright_distance','first'),
        faint_distance=('faint_distance','first'),views=('direction','size'),
        ambiguous=('ambiguous','sum'),original_T=('old_T','sum'),centroid_T=('anchor_T','sum'),
        original_ST=('old_ST','sum'),stable_T=('stable_T','sum'))
    fields.to_csv(out/'fields.csv',float_format='%.8g')
    assert (focus.old_ST==focus.stable_T).all()
    retry=data[data.limit==480]
    both=retry.merge(data[data.limit==120],on=['cohort','id','arm','direction','fraction'],validate='one_to_one')
    assert len(both)==len(retry)
    print(len(retry),'replayed rows,',sum((both['stable_'+k+'_x']!=both['stable_'+k+'_y']).sum()
                                          for k in RULES),'stabilized rule changes')
if __name__=='__main__':summarize(*map(Path,sys.argv[1:]))

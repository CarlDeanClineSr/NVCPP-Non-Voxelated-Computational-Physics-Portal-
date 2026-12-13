"""Cross-check both full analyses and extract small tables for the V2.5 report."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import pandas as pd
from plan_motion import REGIMES, SITES

KEYS=['site','regime','arm','kind','shift','fraction','rule']


def budget(root, retry, dest):
    """One row per retained model that failed or reached 120, irrespective of view count."""
    records=[]
    for i in range(216):
        for regime in REGIMES:
            for site in SITES:
                name=f'{i:03}_{regime}_{site}.fit'
                read=lambda path:json.loads(gzip.decompress(path.read_bytes()))
                old=read(root/name)
                for stage,group,key in [('AB','starts','steps'),('ABC','cases','calls')]:
                    for tag,case in old[group].items():
                        for model,m in case.get('fit',case)['fits'].items():
                            if m[key]<120 and m['ok']:
                                continue
                            new=read(retry/name)[group][tag]
                            z=new.get('fit',new)['fits'][model]
                            records.append([name,stage,tag,model,m['ok'],m[key],m['bic'],
                                            z['ok'],z[key],z['bic']])
    with (dest/'budget.csv').open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('file stage case model primary_ok primary_n primary_bic retry_ok retry_n retry_bic'.split())
        w.writerows(records)


def summarize(primary,secondary,stats,root,retry,dest):
    dest.mkdir(exist_ok=True)
    original,updated=[pd.read_csv(d/'by_fraction.csv') for d in (primary,secondary)]
    rates=pd.read_csv(stats/'rates.csv')
    cross=original.merge(rates,on=KEYS,validate='one_to_one')
    assert len(cross)==len(original)==len(updated)==3936
    assert (cross.events==cross['count']).all() and (cross.event_ids==cross.affected_fields).all()
    center=(cross.site=='center') & (cross.regime=='regional')
    view=cross[center][KEYS+['n','fit_failed','uncertain','explicit_no','D_survivors','E_rejected',
                            'events','event_ids','losses','changed_ids','pct','lo_pct','hi_pct',
                            'vs_base_pp','lo_vs_base_pp','hi_vs_base_pp','false_directions',
                            'strict_false','strict_joint']]
    view.to_csv(dest/'center.csv',index=False,float_format='%.6g')
    refs=pd.read_csv(primary/'references.csv')
    thresh=pd.read_csv(primary/'thresholds.csv')
    site=thresh[(thresh.scope=='strict') & (thresh.gate=='false_only') & (thresh.kind=='jitter')]
    cells=refs.merge(site,on=['site','regime','rule'],validate='one_to_one')
    assert len(cells)==96
    cells.to_csv(dest/'site_checks.csv',index=False)
    states=pd.read_csv(retry/'states.csv').set_index(['cohort','rule','stage','state']).views
    for phase,data in [('primary',original),('secondary',updated)]:
        assert data.n.sum()==3400704 and data.flagged_calls.sum()==0 and data.missing_score.sum()==0
        for (rule,pos),block in data.groupby(['rule',data.kind=='positive']):
            cohort='positive' if pos else 'control'
            counts=states.loc[cohort,rule,phase]
            expected=dict(numerical_failure=block.fit_failed.sum(), uncertain=block.uncertain.sum(),
                          no=block.explicit_no.sum(), D_rejected=block.D_rejected.sum(),
                          E_rejected=block.E_gain_rejected.sum(), veto=block.veto.sum(),
                          mislocalized_call=block.location_miss.sum())
            expected['recovered' if pos else 'false_call']=block.events.sum()
            assert counts.sum()==block.n.sum() and all(counts.get(k,0)==v for k,v in expected.items())
    for stem in ['by_fraction','by_direction','references','thresholds']:
        a,b=[pd.read_csv(d/(stem+'.csv')) for d in (primary,secondary)]
        changed=~(a.eq(b) | (a.isna() & b.isna())).all(axis=1)
        print(stem,len(a),'rows,',sum(changed),'differ')
        if changed.any():
            pd.concat([a[changed].assign(stage='primary'),b[changed].assign(stage='secondary')]).to_csv(
                dest/('diff_'+stem+'.csv'),index=False)
    budget(root,retry,dest)
    print('Counts, IDs and all terminal states verified.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ['primary','secondary','stats','root','retry','dest']:
        cli.add_argument(name,type=Path)
    summarize(**vars(cli.parse_args()))

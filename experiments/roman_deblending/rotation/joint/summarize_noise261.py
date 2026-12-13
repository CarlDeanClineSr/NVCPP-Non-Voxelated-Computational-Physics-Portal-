"""Audit noise-only replay, keep E-only and end-to-end estimates separate."""
from pathlib import Path
import sys
import pandas as pd
from motion_runner import require,j

def run(results,shadow,parent,out):
    fits=pd.read_csv(results/'fits.csv')
    views=pd.read_csv(results/'views.csv')
    conditional=pd.read_csv(shadow/'conditional.csv',dtype={'call_bits':str})
    require(len(conditional)==164 and all(len(z.call_bits)==200 and z.call_bits.count('1')==z.track_calls
            for z in conditional.itertuples()),'E trial mismatch')
    ids=['field','scene','draw']
    keys=ids+['direction','fraction']
    require(not fits.duplicated(ids+['limit']).any() and not views.duplicated(keys+['limit']).any(),'duplicates')
    primary=views[views.limit==120].copy()
    retry=views[views.limit==480]
    original=primary[primary.draw<0]
    archived=pd.read_csv(parent/'decisions.csv')
    archived=archived.query('cohort=="fresh" and id in [16,18] and arm=="C" and limit==120')
    comp=original.merge(archived,left_on=['field','direction','fraction'],right_on=['id','direction','fraction'],validate='one_to_one')
    require(len(comp)==64 and all((comp[k]==comp['stable_'+k]).all() for k in j.RULES),'original decisions differ')
    matched=retry.merge(primary,on=keys,suffixes=('_retry',''),validate='one_to_one')
    require(len(matched)==len(retry) and (matched.E_hash_retry==matched.E_hash).all(),'bad replay')
    changes=sum((matched[k]!=matched[k+'_retry']).sum() for k in j.RULES)
    f=fits.query('draw>=0 and limit==120')
    data=primary.query('draw>=0').copy()
    require(len(f)==80 and len(data)==2560 and all(len(g)==(56 if i==16 else 8)
            for (i,_,_),g in data.groupby(ids)),'incomplete')
    require(len(f[(f.status!='yes')|(f.failures>0)|(f.exhausted>0)])==len(fits[fits.limit==480]),'retry ledger')
    data['called']=data.stop.eq('call')
    require((data.called==data['T']).all(),'localization failure, report separately')
    alt=data.query('scene=="positive" and template=="sky" and alt_T==1')
    require(alt.alt_error.le(1).all(),'alternative outside location tolerance')
    data['proposed']=data.status.eq('yes')
    data['mixed_call']=data['T'].where(data.template.eq('mixed'),data.alt_T)
    data['sky_call']=data['T'].where(data.template.eq('sky'),data.alt_T)
    group=['field','scene','fraction','direction']
    detail=data.groupby(group).agg(draws=('draw','size'),proposals=('proposed','sum'),track_calls=('T','sum'),
           old_track=('old_T','sum'),mixed_calls=('mixed_call','sum'),sky_calls=('sky_call','sum'),
           fixed_gain=('E_bright','mean'),track_gain=('track','mean'),gap_px=('gap','first')).reset_index()
    out.mkdir()
    detail.to_csv(out/'by_direction.csv',index=False,float_format='%.5g')
    by_draw=data.groupby(ids).agg(views=('draw','size'),calls=('T','sum'),old_calls=('old_T','sum'),
            mixed_calls=('mixed_call','sum'),sky_calls=('sky_call','sum')).reset_index()
    f.merge(by_draw,on=ids,validate='one_to_one').to_csv(out/'draws.csv',index=False,float_format='%.7g')
    stops=pd.crosstab([data.scene,data.fraction],data.stop)
    stops.to_csv(out/'stops.csv')
    conditional.drop(columns='call_bits').to_csv(out/'E_only.csv',index=False,float_format='%.7g')
    positive=data[data.scene=='positive']
    print('Field 18 mixed check',pd.crosstab(positive['T'],positive.mixed_call))
    print('Changed calls by draw and first stop')
    print(data[data.old_T!=data['T']].groupby(['scene','draw','stop']).size())
    print('original views',len(comp),'new',len(data),'retry',len(retry),'changed',changes)
    print(f.groupby('scene')[['retained','failures','failed_trials','exhausted']].sum())
    print(pd.crosstab(f.scene,f.status))
    print(data.groupby(['scene','fraction'])[['T','old_T','mixed_call','sky_call']].sum())
    print(stops.to_string())
    print(data.query('scene=="positive"').groupby(['status','template'])['T'].agg(['size','sum']))
    print(detail.query('scene=="positive" or (scene=="bright_narrow" and direction=="N")').to_string(index=False))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

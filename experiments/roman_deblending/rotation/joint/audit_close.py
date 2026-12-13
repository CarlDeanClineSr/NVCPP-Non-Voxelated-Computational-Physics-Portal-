"""Verify paired alternatives and check fresh draws against frozen fits."""
from close_v24 import (f, cal, v, p, det, np, render, selected, assess, GAPS, Path, gzip, json,
                       ProcessPoolExecutor)
from repeat_close import N_DRAWS
from compare_close import gains
import pandas as pd


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def check(job):
    i, data = job
    info, truth, ref = f.scene(i,'aligned')
    n = info['noise']
    original = read(Path('close_first')/f"{i}_{int(info['gap']*10)}.fit")['measured']['abc']
    base_d = v.old.assess(original,ref(3),90,n)
    extra = []
    for rep, group in data.groupby('rep'):
        draw = read(Path('close_reps')/f'{i}_{rep:02}.draw')
        seed = draw['seed']
        assert (group.seed==seed).all() and len(set(group.gap)) == len(set(GAPS)|{info['gap']})
        for dr in det.DIRECTIONS:
            delta = det.shift(4,dr)
            q = cal.weights('bilinear',delta)@np.array(draw['stars'])
            base_call, _ = assess(original,base_d,ref(4,delta),delta,q,n)
            for r in group.loc[group.direction==dr].itertuples():
                fit = draw['fits'][str(float(r.gap))]['abc']
                assert r.proposed==int(fit['proposed'])
                if not r.call and not r.original_gap:
                    continue
                D = render(info,truth,r.gap,3,noise_seed=seed)[0]
                d = v.old.assess(fit,D,90,n)
                E = render(info,truth,r.gap,4,delta,noise_seed=seed)[0]
                event, e = assess(fit,d,E,delta,q,n)
                assert event==r.call
                inner = None
                if event:
                    assert np.isclose(e['single'],r.E_single) and np.isclose(e['fixed'],r.E_fixed)
                    assert np.isclose(gains(fit,E,delta,q,n)['track'],r.E_track)
                    pars = np.asarray(fit['fits'][fit['template']]['p'])
                    target = pars[5:7]+delta-np.rint(delta)+v.rot(-90)@pars[7:9]
                    model = p.prediction(fit,fit['template'],delta,-90,q)
                    null = p.prediction(fit,'single',delta,-90,q)
                    gain = ((E-null)**2-(E-model)**2)/(100+n*n+np.maximum(null-1000,0))
                    inner = gain[np.hypot(v.old.X-target[0],v.old.Y-target[1])<=1.5].sum()
                extra.append(dict(id=i,rep=rep,gap=r.gap,direction=dr,inside_1p5=inner,
                                  calibration_only=base_call if r.original_gap else None))
    return extra


def audit():
    if not __debug__:
        raise ValueError('enable assertions')
    ids = selected()
    base = pd.read_csv('close_first/views.csv')
    assert len(base)==496 and base.sweep.sum()==480 and base.original.sum()==96
    assert not base.duplicated(['id','gap','direction']).any()
    for row in base.drop_duplicates('fit_sha').itertuples():
        path = Path('close_first')/f'{row.id}_{int(row.gap*10)}.fit'
        fit = p.read(path,row.fit_sha)
        assert all(m['ok'] for a in ('measured','oracle') for s in ('ab','abc')
                   for m in fit[a][s]['fits'].values())
    a = pd.read_csv('close_checks/paired.csv')
    b = pd.read_csv('close_swap/audit.csv')
    both = a.merge(b,on=['id','kind','direction'],validate='one_to_one')
    assert len(both)==4608
    for m in ['swap','track']:
        np.testing.assert_allclose(both[m],both['E_'+m],atol=1e-8,equal_nan=True)
        assert ((both.event.eq(1)&both[m].gt(10))==both['add_'+m]).all()
    maps = pd.read_csv('close_maps/pixel_summary.csv')
    original = base[base.original==1].merge(maps,on=['id','direction','gap','call'],validate='one_to_one')
    assert len(original)==96 and original.call.sum()==19
    np.testing.assert_allclose(original.single, original.E_single,atol=1e-8)
    np.testing.assert_allclose(original.fixed, original.E_fixed,atol=1e-8)
    data = pd.read_csv('close_reps/noise.csv')
    keys = ['id','rep','gap','direction']
    assert set(data.id)==set(ids) and not data.duplicated(keys).any()
    assert len(data)==496*N_DRAWS and data.sweep.sum()==480*N_DRAWS
    assert data.seed.nunique()==12*N_DRAWS and data.original_gap.sum()==96*N_DRAWS
    with ProcessPoolExecutor(6) as pool:
        extra = [r for batch in pool.map(check,data.groupby('id')) for r in batch]
    full = data.merge(pd.DataFrame(extra),on=keys,how='left',validate='one_to_one')
    assert full.inside_1p5.count()==full.call.sum() and full.calibration_only.count()==96*N_DRAWS
    full.to_csv('close_reps/checked.csv',index=False)
    u = full.drop_duplicates(['id','rep','gap'])
    print(len(u)*8,'retained noise fits,',u.failed.sum(),'failures')
    print('Checked all primary-fit hashes, 4608 paired views, 96 maps and',len(data),'noise records')


if __name__=='__main__':
    audit()

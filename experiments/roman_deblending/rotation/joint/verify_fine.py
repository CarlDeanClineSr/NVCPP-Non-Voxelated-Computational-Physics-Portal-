"""Compare separate clean runs, regenerate images and independently check acceptance."""
from fine_v24 import *
from collections import Counter


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def verify_one(job):
    folder,i=job
    prefix=folder/f'{i:03}'
    calibration=read(prefix.with_suffix('.cal'))
    starts=read(prefix.with_suffix('.ab'))
    cases=read(prefix.with_suffix('.abc'))
    sha=p.digest(prefix.with_suffix('.abc').read_bytes())
    logged=read(prefix.with_suffix('.log'))
    index={(r['kind'],r['distance'],r['direction'],r['method']):r for r in logged}
    assert len(index)==len(logged)==len(kinds(i))*144
    assert set(cases)==set(kinds(i))
    assert len(starts)==(2 if len(cases)==4 else 1)
    assert len(calibration['stars'])==6 and len(calibration['grid'])==72
    assert all(np.isfinite(s['q']).all() and np.isfinite(s['cov']).all() for s in calibration['stars'])
    counts=Counter()
    for f in list(starts.values())+[c['fit'] for c in cases.values()]:
        for z in f['fits'].values():
            assert np.isfinite([z['bic'],*z['p']]).all()
            counts['fit']+=1
            counts['failed']+=int(not z['ok'])
    for kind,case in cases.items():
        info,truth,frame=scene(i,kind)
        A,B,C,D=map(frame,range(4))
        assert case['initial'] in starts and case['initial']==p.digest(np.stack([A,B]).tobytes())
        assert case['abc_hash']==p.digest(np.stack([A,B,C]).tobytes())
        fit=case['fit']
        decision=v.v2.decide(fit,info['angle'])['sky']
        assert fit['proposed']==(decision['status']=='yes') and fit['template']==decision['model']
        pos=np.array(fit['fits'][fit['template']]['p'])
        err=np.linalg.norm(pos[5:7]+pos[7:9]-np.add(info['center'],info['offset']))
        for (dist,dr,shift),grid in zip(SHIFTS,calibration['grid']):
            assert np.array_equal(grid['shift'],shift) and np.isclose(np.linalg.norm(shift),dist)
            E=frame(4,shift)
            for method in METHODS:
                r=index[kind,dist,dr,method]
                assert r['id']==i and r['sha']==sha
                assert r['D_hash']==p.digest(D.tobytes()) and r['E_hash']==p.digest(E.tobytes())
                assert np.isclose(r['Q'],dist/grid[method]['optics'][0])
                assert np.isclose(r['true_Q'],dist/cal.optics(truth(shift))[0])
                assert all(np.isfinite(z) for z in r.values() if isinstance(z,float))
                passed=fit['proposed']
                for tag,obs,delta,roll,q in [('D',D,p.ZERO,90,[*pos[1:4],fit['beta']]),
                                            ('E',E,shift,-90,grid[method]['q'])]:
                    if not fit['proposed']:
                        assert r[tag+'_single'] is None and r[tag+'_fixed'] is None
                        continue
                    pred=p.prediction(fit,fit['template'],delta,roll,q)
                    for m in ('single','fixed'):
                        base=p.prediction(fit,m,delta,roll,q)
                        gain=np.sum((pred-base)*(2*obs-pred-base)/(100+info['noise']**2+np.maximum(base-1000,0)))
                        assert np.isclose(gain,r[tag+'_'+m],rtol=1e-10,atol=1e-8)
                        passed=passed and gain>10
                assert r['call']==passed and r['hit']==(passed and kind not in CONTROLS and err<=1)
                counts['rows']+=1
    return counts


def verify(folder,other):
    assert folder.resolve()!=other.resolve()
    names=['decisions.csv']+[f'{i:03}.{ext}' for i in range(N) for ext in ('ab','abc','cal','log')]
    checks=[]
    for name in names:
        raw=(folder/name).read_bytes()
        assert raw==(other/name).read_bytes(),name
        checks.append(f'{p.digest(raw)}  {name}')
    print(len(names),'identical files',flush=True)
    with (folder/'decisions.csv').open() as f:
        rows=csv.DictReader(f)
        for i in range(N):
            for log in read(folder/f'{i:03}.log'):
                assert next(rows)=={k:str(v) if v is not None else '' for k,v in log.items()}
        assert next(rows,None) is None
    with ProcessPoolExecutor(7) as pool:
        counts=sum(pool.map(verify_one,((folder,i) for i in range(N))),Counter())
    print(counts,flush=True)
    assert counts['rows']==82944 and counts['fit']==3744
    (folder/'SHA256SUMS').write_text('\n'.join(checks)+'\n')
    print('Verified')


if __name__=='__main__':
    import sys
    if not __debug__:
        raise ValueError('enable assertions')
    verify(Path(sys.argv[1]),Path(sys.argv[2]))

"""Verify complete pilot pairs using independently regenerated pixels."""
from joint_v24 import *


def verify(folder,replay):
    expected={'summary.csv'}|{f'{i:02}-{b}.{ext}' for i in range(36) for b in (0,1) for ext in ('abc','de')}
    for root in (folder,replay):
        assert {p.name for p in root.iterdir()}==expected
    for name in expected:
        assert (folder/name).read_bytes()==(replay/name).read_bytes()
    with (folder/'summary.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==864
    for i in range(36):
        for b in (0,1):
            info,truth,frame=scene(i,b)
            batch=[r for r in rows if int(r['id'])==i and int(r['regional'])==b]
            assert {(r['method'],int(r['distance'])) for r in batch}=={(m,d) for m in cal.METHODS for d in PILOT}
            path=folder/f'{i:02}-{b}.abc'
            x=read(path,batch[0]['sha'])
            y=read(path.with_suffix('.de'),batch[0]['repeats'])
            assert np.array_equal(x['abc'],[frame(k) for k in range(3)])
            assert np.array_equal(y['D'],frame(3))
            for r in batch:
                assert r['sha']==batch[0]['sha'] and r['repeats']==batch[0]['repeats']
                k=PILOT.index(int(r['distance']))
                delta=det.shift(PILOT[k],r['direction'])
                assert np.array_equal(y['E'][k],frame(4,delta))
                a=x['arms'][r['method']]
                f=a['fit']
                for m,fit in f['fits'].items():
                    assert fit['ok'] and np.isfinite(fit['slice']).all()
                    assert np.shape(fit['residuals'])==(3,27,27) and np.isfinite(fit['residuals']).all()
                d=confirm_D(f,np.array(y['D']),a['estimates'][0]['q'],info['noise'])
                e=confirm_E(f,np.array(y['E'][k]),delta,a['estimates'][k]['q'],info['noise'])
                for tag,gains in [('D',d),('E',e)]:
                    for m,g in gains.items():
                        assert np.isfinite(g) and float(r[tag+'_'+m])==g
                assert evaluate_decision(d,e)==int(r['call'])
                assert not (r['group']=='control' and int(r['call']))
    print('145 files identical, 864 paired decisions verified')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    verify(Path(sys.argv[1]),Path(sys.argv[2]))

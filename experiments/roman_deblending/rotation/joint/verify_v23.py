"""Rebuild all science pixels and check each sealed decision."""
from joint_v23 import *


def verify(folder):
    with (folder/'summary.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==2*N
    for i in range(N):
        info,frame=scene(i)
        images=[frame(k) for k in range(4)]
        path=folder/f'{i:04}.ab'
        initial=json.loads(path.read_bytes())
        for r in rows[2*i:2*i+2]:
            assert r['pixels']==digest(np.stack(images).tobytes())
            assert all(str(v)==r[k] for k,v in info.items())
            mode=r['mode']
            data=v2._check(path.with_suffix('.abc').read_bytes(),r['sha'])[mode]
            assert all(data[k]==v for k,v in initial[mode].items())
            for key in ('ref','global','local'):
                fit=data[key]
                prop=v2.decide(fit,info['angle'])['sky']
                passed=prop['status']=='yes'
                assert passed==int(r[key+'_pre']) and prop['model']==fit['template']
                for tag,k,t in ([('C',2,-30)] if key=='ref' else [])+[('D',3,90)]:
                    gains=old.assess(fit,images[k],t,info['noise'])
                    for m,x in gains.items():
                        assert float(r[key+'_'+tag+m])==x
                    passed=passed and min(gains.values())>10
                assert passed==int(r[key+'_call'])
                p=np.array(fit['fits'][fit['template']]['p'])
                dist=np.linalg.norm(p[5:7]+p[7:9]-[info['x']+info['dx'],info['y']+info['dy']])
                assert int(r[key+'_hit'])==(passed and dist<=1 and info['group'] in GROUPS[:2])
    return rows


def report(rows):
    print('# Joint fitting V2.3 paired results')
    for mode in ('matched','regional'):
        print('\n## '+mode.capitalize()+' calibration\n')
        print('| Scene | Fields | V2.2 | ABC all five | ABC two nearest |')
        print('|---|---:|---:|---:|---:|')
        for g in GROUPS:
            sub=[r for r in rows if r['mode']==mode and r['group']==g]
            assert len(sub)==108
            metric='_hit' if g in GROUPS[:2] else '_call'
            counts=[sum(int(r[k+metric]) for r in sub) for k in ('ref','global','local')]
            print('|',g,'| 108 |',' | '.join(map(str,counts)),'|')
        pos=[r for r in rows if r['mode']==mode and r['group'] in GROUPS[:2]]
        for key in ('global','local'):
            delta=[int(r[key+'_hit'])-int(r['ref_hit']) for r in pos]
            print(f'\n{key.capitalize()} fit gained {delta.count(1)} and lost {delta.count(-1)} recoveries against V2.2.')
    print('\nFirst two rows per table count recoveries within one pixel. Other rows count false confirmations by construction. Compare like rows across methods. Repeated optical modes share science images. See [design and limitations](V23.md).')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    report(verify(Path(sys.argv[1])))

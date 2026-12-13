"""Check frozen predictions and reproduce every confirmation score."""
from joint_v22 import *
import sys


def review(folder):
    with (folder/'summary.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==1296
    for i in range(N):
        info,frame,profile=scene(i)
        batch=[r for r in rows if int(r['id'])==i]
        A,B,C,D=map(frame,range(4))
        raw=(folder/f'{i:04}.json').read_bytes()
        frozen=v2._check(raw,batch[0]['sha'])
        assert frozen['inputs']==digest(np.stack([A,B,*stars(info,profile)]).tobytes())
        fits=frozen['fits']
        anchor_fit=fits['v2']
        p=np.array(anchor_fit['fits'][anchor_fit['template']]['p'])
        anchor=p[5:7]+rot(-30)@p[7:9]
        labels=['ordinary']
        if info['group']=='vanished':
            labels+=['0','0.5','1','2','4']
        assert [r['scenario'] for r in batch]==labels
        for r in batch:
            assert all(str(v)==r[k] for k,v in info.items())
            obs=C
            if r['scenario']!='ordinary':
                d=float(r['scenario'])
                direction=rot(np.random.default_rng([info['seed'],400]).uniform(0,360))@np.array([1.,0.])
                rng=np.random.default_rng([info['seed'],499+labels.index(r['scenario'])])
                signal=info['flux']*(profile(np.array([info['x'],info['y']]))+profile(anchor+d*direction)/info['ratio'])
                obs=rng.poisson(100+signal)+rng.normal(900,info['noise'],(27,27))
            assert digest(np.stack([obs,D]).tobytes())==r['cd']
            for name,fit in fits.items():
                assert int(r[name+'_pre'])==fit['proposed']
                for tag,pixels,angle in [('C',obs,-30),('D',D,90)]:
                    gains=assess(fit,pixels,angle,info['noise'])
                    assert int(r[name+'_'+tag])==(bool(gains) and min(gains.values())>10)
                    for m,g in gains.items():
                        assert float(r[name+'_'+tag+'_'+m])==g
                assert int(r[name+'_CD'])==int(r[name+'_C'])*int(r[name+'_D'])
    print(N,'fields verified')
    main=[r for r in rows if r['scenario']=='ordinary']
    pos=[r for r in main if r['group'] in ('sky','mixed')]
    neg=[r for r in main if r['group'] not in ('sky','mixed')]
    for beta in ('1.9','3.0'):
        sub=[r for r in main if r['beta']==beta]
        for w in ('fixed_width','width'):
            print(beta,w,np.median([100*(float(r[w])/np.sqrt(float(r['major'])*float(r['minor']))-1) for r in sub]))
        print('beta estimate',np.median([float(r['estimated_beta']) for r in sub]))
    baseline=set()
    for name in ('v2','v21','v22'):
        for tag in ('C','CD'):
            key=name+'_'+tag
            hits={r['id'] for r in pos if int(r[key]) and float(r[name+'_error'])<=1}
            if key=='v2_C':
                baseline=hits
            print(key,len(hits),'gain loss',len(hits-baseline),len(baseline-hits),'broad',sum(r['id'] in hits and r['beta']=='1.9' for r in pos),'false',[r['id'] for r in neg if int(r[key])])
            print('alignment',[sum(int(r[key]) for r in rows if r['scenario']==d) for d in ['0','0.5','1','2','4']])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('run without -O')
    review(Path(sys.argv[1]))

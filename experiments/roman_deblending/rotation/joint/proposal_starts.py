"""Exploratory search using only center/regional development A-C and calibration."""
import proposal_diagnostics as d
from concurrent.futures import ProcessPoolExecutor
import sys
from pathlib import Path
from motion_runner import v,np,p
import copy

def one(args):
    root,i=args
    name=root/f'{i:03}_regional_center'
    _,sha,_=d.json.loads(name.with_suffix('.done').read_bytes())
    record=p.read(name.with_suffix('.fit'),sha)
    info,_,frame=d.r.scene(i,'regional','center',True)
    a,n=info['angle'],info['noise']
    images=[frame('positive',k)[0] for k in range(3)]
    case=record['cases']['positive']
    assert p.digest(np.stack(images).tobytes())==case['pixels']
    best=copy.deepcopy(case['fit'])
    init=copy.deepcopy(record['starts'][case['start']])
    failed=0
    for radius in (3.,6.):
        for t in range(0,360,60):
            for m in ('fixed','sky','mixed'):
                init['fits'][m]['p'][7:9]=(v.rot(t)@[radius,0]).tolist()
            fit=v.abc(*images,a,n,np.array(record['center']['q']),init)
            for m,z in fit['fits'].items():
                if not z['ok']: failed+=1
                elif z['bic']<best['fits'][m]['bic']: best['fits'][m]=z
    s=v.v2.decide(best,a)['sky']
    z=np.array(best['fits'][s['model']]['p'])
    error=np.linalg.norm(z[5:7]+z[7:9]-info['center']-info['offset'])
    return dict(id=i,error=error,original=case['fit']['proposed'],status=s['status'],failed_trials=failed,
                single_gain=s['delta']['single'],fixed_gain=s['delta']['fixed'])
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        z=d.pd.DataFrame(pool.map(one,[(Path(sys.argv[1]),i) for i in range(108)]))
    print(z[z.original!=(z.status=='yes')],z.failed_trials.sum())
    z.to_csv(sys.argv[2],index=False)

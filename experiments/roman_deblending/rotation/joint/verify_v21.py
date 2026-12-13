"""Verify all seals and regenerate development pixels and scores."""
from joint_v21 import *
import sys


def verify(folder):
    with (folder/'summary.csv').open() as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=N:
        raise ValueError('incomplete')
    for i,r in enumerate(rows):
        info, frame, profile=scene(i)
        sealed=v2._check((folder/f'{i:04}.json').read_bytes(),r['sha'])
        A,B,C,D=map(frame,range(4))
        ab=digest(np.stack([A,B]).tobytes())
        if any(str(v)!=r[k] for k,v in info.items()) or digest(np.stack([A,B,C,D,*stars(info,profile)]).tobytes())!=r['pixels']:
            raise ValueError('inputs changed')
        med=np.median(sealed['estimates'],axis=0)
        for name in ('free','cal'):
            pair=sealed[name]
            obj=json.loads(json.loads(pair['C'][0])['v1'])
            if obj['ab_hash']!=ab:
                raise ValueError('A+B mismatch')
            for fit in obj['joint']['fits'].values():
                if name=='cal' and not np.array_equal(med,fit['p'][1:4]):
                    raise ValueError('wrong calibration')
            for k,v in score(info,pair,C,D).items():
                if ('' if v is None else str(v))!=r[name+'_'+k]:
                    raise ValueError('score mismatch')
    print(N,'verified')
    pos=[r for r in rows if r['group'] in ('sky','mixed')]
    neg=[r for r in rows if r['group'] not in ('sky','mixed')]
    for mode in ['free_C','cal_C','free_CD','cal_CD']:
        hit=lambda r:r[mode+'_hit']=='1'
        print(mode,'hits, gained, lost, mislocalized',sum(map(hit,pos)),
              sum(hit(r) and r['free_C_hit']=='0' for r in pos),
              sum(not hit(r) and r['free_C_hit']=='1' for r in pos),
              sum(r[mode]=='1' and not hit(r) for r in pos))
        print('false',[(r['id'],r['group']) for r in neg if r[mode]=='1'])
        print('sky, mixed, broad, matched',*[sum(hit(r) for r in pos if r[key]==val)
             for key,val in [('group','sky'),('group','mixed'),('beta','1.9'),('beta','3.0')]])
    for beta in ('1.9','3.0'):
        print(beta,'width error %',np.percentile([100*float(r['width_error']) for r in rows if r['beta']==beta],[5,50,95]))


if __name__=='__main__':
    verify(Path(sys.argv[1]))

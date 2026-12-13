"""Paired development-only A-E noise replay. Never change geometry or calibration."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
import sys
import motion_runner as r
from motion_runner import np,p,v,det,require
import proposal_v26 as search

PIN='01aec96df8a79f983c140ebf6a74ff686e48d0cf1618ca08bfe567cdff2a3688'
KINDS={16:('bright_narrow','jitter'),18:('positive','alias')}
DRAWS=20

def inputs(root,i):
    require(i in KINDS and r.digest_file(root/'SHA256SUMS')==PIN,'wrong development input')
    hashes={name:h for h,name in (s.split() for s in (root/'SHA256SUMS').read_text().splitlines())}
    def read(ext):
        name=f'{i}_{ext}' if ext.endswith('.fit') else f'{i}.{ext}'
        return p.read(root/name,hashes[name])
    data=read('input')
    meta=data['meta']
    with patch.object(r,'identity',return_value=(meta['seed'],meta['cell'])):
        info,truth,frame=r.scene(i,'steep',meta['site'])
    require(p.pack(info)==p.pack(meta),'geometry mismatch')
    return data,frame,read

def render(frame,i,kind,seed,k,delta=p.ZERO,f=0):
    # Change only the five Poisson/read-noise streams. Preserve per-exposure jitter.
    original=np.random.default_rng
    def reroute(key):
        if key==[150281000+i,k+1]:
            return original([seed,k+1])
        return original(key)
    with patch.object(np.random,'default_rng',reroute):
        return frame(kind,k,delta,f)

def pixels(frame,i,kind,seed):
    for d in det.DIRECTIONS:
        for f in ((0,.25,.375,.5,.625,.75,1) if i==16 else (0,)):
            yield f'{d}_{f}',render(frame,i,kind,seed,4,det.shift(4,d),f)

def check(root):
    for i in KINDS:
        data,frame,read=inputs(root,i)
        raw=read('pixels')
        kind=KINDS[i][0]
        seed=data['meta']['seed']
        for k in range(4):
            img=render(frame,i,kind,seed,k)[0]
            require(np.array_equal(img,data['abc'][k] if k<3 else raw['D']),'original ABCD mismatch')
        for key,(im,aux) in pixels(frame,i,kind,seed):
            require(np.array_equal(im,raw[key]),'original E mismatch')
    print('Original pixels matched',flush=True)

def job(args):
    root,dest,i,k,draw=args
    data,frame,read=inputs(root,i)
    seed=150282000+100*i+draw
    kind=KINDS[i][k]
    meta=data['meta']
    abc=np.stack([render(frame,i,kind,seed,t)[0] for t in range(3)])
    med=np.median([s['q'] for s in data['stars']],axis=0)
    prior=None
    for limit in (120,480):
        rec=search.trial(abc,meta['angle'],meta['noise'],data['center'],med,limit,prior)
        rec.update(abc=abc,seed=seed,scene=kind,calibration=p.digest(p.pack(data['stars'])))
        name=f'{i}_{k}_{draw:02}_{limit}.fit'
        r.seal(dest/name,p.pack(rec))
        ab_bad=any(not m['ok'] or m['steps']>=limit for m in rec['start']['fits'].values())
        bad=any(not m['ok'] or m['calls']>=limit for m in search.retained(rec))
        if not (bad or ab_bad or not rec['arms']['C']['fit']['proposed']):break
        if not ab_bad:prior=rec['start']
    return name

def run(root,dest,workers):
    check(root)
    dest.mkdir()
    jobs=[(root,dest,i,k,d) for k in (0,1) for d in range(DRAWS) for i in KINDS]
    with ProcessPoolExecutor(workers) as pool:
        for n,name in enumerate(pool.map(job,jobs)):
            if n%4==3:print(n+1,name,flush=True)
    r.seal(dest/'SHA256SUMS',''.join(f'{r.digest_file(f)}  {f.name}\n' for f in sorted(dest.iterdir())).encode())

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))

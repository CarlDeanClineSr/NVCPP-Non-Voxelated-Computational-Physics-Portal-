"""Disposable smoke study. This module never reads the validation manifest."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import joint_fit as jf

CASES = ('sky','mixed','single','fixed','transient','blank')


def scene(i):
    if not 0<=i<144:
        raise ValueError('development indices only')
    seed = 72000000+i
    group = CASES[i%6]
    t = i//6
    gap = (3,5,8)[t%3]
    ratio = (3,8,12)[(t//3+t)%3]
    angle = (15,30,45)[(t//2)%3]
    noise = (6,12)[t%2]
    beta = 1.9 if t%4==3 else 3
    gen = np.random.default_rng(seed)
    center = gen.uniform(-.45,.45,2)
    offset = jf.rot(gen.uniform(0,360))@np.array([gap,0.])
    width = gen.uniform(2.6,4)
    axis = gen.uniform(.75,1)
    theta = gen.uniform(0,np.pi)
    scale = width/(2*np.sqrt(2**(1/beta)-1))
    def profile(point):
        u,v = jf.rot(-np.degrees(theta))@np.stack(
            [jf.ref.X-point[0],jf.ref.Y-point[1]]).reshape(2,-1)
        k = (1+(u/scale)**2+(v/(scale*axis))**2)**(-beta)
        return k.reshape(27,27)/k.sum()
    primary = profile(center)
    flux = (4000,8000)[(t//2)%2]
    def frame(k):
        rng = np.random.default_rng([seed,k,113])
        signal = primary*(0 if group=='blank' else flux)
        if group in ('sky','mixed'):
            signal += flux/ratio*profile(center+jf.rot((0,angle,-30)[k])@offset)
        if group in ('fixed','mixed') or (group=='transient' and k==t%3):
            factor = (.5,1,2)[t%3] if group=='mixed' else 1
            signal += factor*flux/ratio*profile(center+offset)
        return rng.poisson(100+signal)+rng.normal(900,noise,(27,27))
    return group,angle,noise,center+offset,frame,beta


def atomic(path,b):
    temp = path.with_suffix('.tmp')
    temp.write_bytes(b)
    os.replace(temp,path)


def one(job):
    folder,i = job
    path = folder/f'{i:03}.ab'
    group,angle,noise,truth,frame,beta = scene(i)
    A,B = frame(0),frame(1)
    blob,sha = jf.seal(A,B,angle,noise)
    atomic(path,blob)
    atomic(path.with_suffix('.sha'),sha.encode())
    result = jf.confirm(path.read_bytes(),path.with_suffix('.sha').read_text(),frame(2))
    data = json.loads(blob)
    row = dict(index=i,seed=72000000+i,group=group,angle=angle,noise=noise,beta=beta,
               reason=data['joint']['reason'],sha=sha)
    for k,(label,gain) in result.items():
        pre = data[k]['choice']
        row[k+'_pre'] = pre
        row[k] = label
        row[k+'_gain'] = gain
        if label in ('sky','mixed'):
            p = data[k]['fits'][label]['p'] if k=='joint' else data[k]['p']
            row[k+'_error'] = float(np.linalg.norm(np.add(p[5:7],p[7:9])-truth)) if group in ('sky','mixed') else None
        else:
            row[k+'_error'] = None
    return row


def block(job):
    directory,b = job
    file = directory/f'block-{b:02}.json'
    receipt = file.with_suffix('.sha256')
    if receipt.exists():
        if hashlib.sha256(file.read_bytes()).hexdigest()!=receipt.read_text():
            raise ValueError('damaged block')
        rows = json.loads(file.read_text())
        for r in rows:
            ab=directory/('%03d.ab'%r['index'])
            if hashlib.sha256(ab.read_bytes()).hexdigest()!=r['sha'] or ab.with_suffix('.sha').read_text()!=r['sha']:
                raise ValueError('damaged fit')
        return rows
    rows = [one((directory,i)) for i in range(6*b,6*b+6)]
    blob = json.dumps(rows,allow_nan=False).encode()
    atomic(file,blob)
    atomic(receipt,hashlib.sha256(blob).hexdigest().encode())
    return rows


def run(directory,workers=1):
    directory.mkdir(exist_ok=True,parents=True)
    stamp = directory/'code.sha256'
    sha = hashlib.sha256(b''.join(Path(x).read_bytes() for x in
                                  (__file__,jf.__file__,jf.ref.__file__))).hexdigest()
    if stamp.exists() and stamp.read_text()!=sha:
        raise ValueError('use a new directory for changed code')
    atomic(stamp,sha.encode())
    with ProcessPoolExecutor(workers) as pool:
        rows = sum(pool.map(block,[(directory,b) for b in range(24)]),[])
    if [r['index'] for r in rows]!=list(range(144)):
        raise ValueError('missing or duplicate records')
    with (directory/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    start=time.perf_counter()
    rows=run(**vars(args))
    print(len(rows),'development fields in',round(time.perf_counter()-start,2),'seconds')

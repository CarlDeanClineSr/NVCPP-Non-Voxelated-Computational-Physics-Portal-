"""Packs one verified shard per block. Default mode is pilot."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import csv
import hashlib
import io
import json
import platform
import random
import shutil
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy
import engine
from schedule import schedule
from preflight import check

GRID = list(schedule())
ROOT = Path(__file__).resolve().parent
CONTROL = [r for r in GRID if r['radius']==3 and r['fwhm']==3.3
           and r['ratio']==8 and r['angle_deg']==30]


def config(mode, block):
    if mode=='controls':
        row = dict(CONTROL[block],block=block,slot=0,arm='control',ratio=0,
                   fold=None,seed_start=61000000+100*block,repeats=100)
        return [row], range(row['seed_start'],row['seed_start']+100)
    rows = GRID[block*11:block*11+11]
    if mode=='pilot':
        rows = [dict(r,seed_start=62000000+block,repeats=1) for r in rows]
    start = rows[0]['seed_start']
    return rows,range(start,start+rows[0]['repeats'])


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda:f.read(1048576),b''):
            h.update(chunk)
        return h.hexdigest()


def context(mode):
    files = [ROOT/n for n in ('runner.py','engine.py','schedule.py','preflight.py')]
    files.append(Path(engine.ref.__file__))
    return dict(mode=mode,code={p.name:digest(p) for p in files},
                schedule=hashlib.sha256(json.dumps(GRID,sort_keys=True).encode()).hexdigest(),
                python=sys.version,platform=platform.platform(),numpy=np.__version__,
                scipy=scipy.__version__,threads=1)


def require(test,message):
    if not test:
        raise ValueError(message)


def pack_table(data):
    out = io.StringIO()
    w = csv.DictWriter(out,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return out.getvalue().encode()


def validate(path,mode,block):
    rows,seeds = config(mode,block)
    labels = ('primary_only',) if mode=='controls' else engine.ref.CLASSES
    with zipfile.ZipFile(path) as z:
        def table(name):
            return list(csv.DictReader(io.StringIO(z.read(name).decode())))
        fields,decisions = table('fields.csv'),table('decisions.csv')
        frames = np.load(io.BytesIO(z.read('frames.npy')),allow_pickle=False)
    require([int(f['seed']) for f in fields]==list(seeds),'field seeds')
    require(frames.shape==(len(seeds),2+len(rows)*len(labels),27,27),'frame shape')
    require(np.isfinite(frames).all(),'nonfinite frames')
    targets = {(s,r['slot'],t):r for s in seeds for r in rows for t in labels}
    for f,imgs in zip(fields,frames):
        require(hashlib.sha256(imgs[0].tobytes()).hexdigest()==f['first_sha256'],'A hash')
        if mode!='controls':
            require(np.array_equal(imgs[2],imgs[3]) and np.array_equal(imgs[2],imgs[4]),'zero images')
    for d in decisions:
        key = (int(d['seed']),int(d['slot']),d['truth'])
        require(key in targets,'unexpected or duplicate decision')
        r = targets.pop(key)
        require(all(d[k]==('' if v is None else str(v)) for k,v in r.items()),'grid metadata')
        require(d['decision'] in (*engine.ref.CLASSES,'uncertain'),'unknown decision')
        if not r['angle_deg']:
            require(d['decision']=='uncertain','zero roll')
        require(np.isfinite([float(d[k]) for k in ('gain','margin','score_fixed',
                'score_mixed','score_sky')]).all(),'invalid scores')
    require(not targets,'missing decisions')
    return dict(fields=len(fields),decisions=len(decisions),
                fit_failures=sum(f['fit_ok']=='0' for f in fields),
                calibration_failures=sum(int(f['cal_status'])<=0 for f in fields),
                calibration_bounds=sum(int(f['cal_bound']) for f in fields))


def atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    os.replace(f.name,path)


def write_block(job):
    directory,mode,b = job
    start = time.perf_counter()
    rows,seeds = config(mode,b)
    fields,decisions,frames = [],[],[]
    for seed in seeds:
        f,d,images = engine.field(rows,seed,mode=='controls')
        fields.append(f)
        decisions.extend(d)
        frames.append(images)
    name = f'block-{b:03d}'
    final = directory/(name+'.zip')
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp)/final.name
        buf = io.BytesIO()
        np.save(buf,np.stack(frames),allow_pickle=False)
        with zipfile.ZipFile(local,'w') as z:
            for key,data in [('fields.csv',pack_table(fields)),
                             ('decisions.csv',pack_table(decisions)),('frames.npy',buf.getvalue())]:
                z.writestr(zipfile.ZipInfo(key),data,compress_type=zipfile.ZIP_DEFLATED)
        stats = validate(local,mode,b)
        sha = digest(local)
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as target:
            with local.open('rb') as src:
                shutil.copyfileobj(src,target)
        os.replace(target.name,final)
        require(digest(final)==sha,'transfer checksum')
        stats.update(block=b,sha256=sha,seconds=time.perf_counter()-start,
                     bytes=final.stat().st_size)
        atomic(final.with_suffix('.json'),json.dumps(stats,sort_keys=True).encode())
    return stats


def execute(directory,mode='pilot',workers=1,limit=None,verify=False):
    require(sys.flags.optimize==0,'preflight requires assertions')
    require(workers>0 and (limit is None or limit>0),'positive workers and limit required')
    check()
    count = 12 if mode=='controls' else 324
    stamp = directory/'run.json'
    signature = context(mode)
    if stamp.exists():
        require(json.loads(stamp.read_text())==signature,'mode, code or runtime mismatch')
    else:
        require(not verify and (not directory.exists() or not any(directory.iterdir())),
                'missing run identity or nonempty destination')
        directory.mkdir(parents=True,exist_ok=True)
        atomic(stamp,json.dumps(signature,sort_keys=True).encode())
    finished, remaining = [],[]
    for b in range(count):
        p = directory/f'block-{b:03d}.zip'
        marker = p.with_suffix('.json')
        if not marker.exists():
            remaining.append(b)
            continue
        stats = json.loads(marker.read_text())
        require(stats['block']==b and p.exists() and digest(p)==stats['sha256'],
                f'corrupt committed shard {b}, quarantine its marker and ZIP before retry')
        if verify:
            require(all(stats[k]==v for k,v in validate(p,mode,b).items()),'bad receipt')
        finished.append(stats)
    if verify:
        require(not remaining,'incomplete run')
    random.Random(63110000).shuffle(remaining)
    jobs = [(directory,mode,b) for b in remaining[:limit]]
    if workers==1 or not jobs:
        finished.extend(map(write_block,jobs))
    else:
        with ProcessPoolExecutor(workers) as pool:
            finished.extend(pool.map(write_block,jobs))
    totals = {k:sum(s[k] for s in finished) for k in ('fields','decisions','bytes',
              'fit_failures','calibration_failures','calibration_bounds')}
    totals.update(blocks=len(finished),new=len(jobs),complete=len(finished)==count)
    print(json.dumps(totals),flush=True)
    return totals


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--mode',choices=['pilot','production','controls'],default='pilot')
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--limit',type=int,help='maximum NEW blocks to process')
    parser.add_argument('--verify',action='store_true',help='audit a complete run without writing')
    execute(**vars(parser.parse_args()))

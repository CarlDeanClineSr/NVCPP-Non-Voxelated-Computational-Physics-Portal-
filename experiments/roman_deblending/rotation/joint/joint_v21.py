"""Development V2.1. No manifest input. Use a new output directory."""
import compare_v2 as base
from compare_v2 import v1, v2, digest, encode, write
from scipy.optimize import least_squares
import numpy as np
from pathlib import Path
import json, csv, argparse
from concurrent.futures import ProcessPoolExecutor

GROUPS = base.GROUPS + ('transient_D',)
# Half fraction balances both levels of all binary factors for every geometry.
GRID = [g for k,g in enumerate(base.GRID) if (k//8 + (k%8).bit_count())%2 == 0]
N = len(GRID)*len(GROUPS)
def scene(i):
    if not 0 <= i < N:
        raise ValueError('invalid disposable field number')
    block, kind = divmod(i, len(GROUPS))
    gap, angle, ratio, beta, flux, noise = GRID[block]
    group = GROUPS[kind]
    seed = 92100000+i
    rng = np.random.default_rng([seed, 0])
    origin = rng.uniform(-.45, .45, 2)
    offset = v1.rot(rng.uniform(0, 360)) @ [gap, 0.]
    width, axis, theta = rng.uniform(2.6, 4), rng.uniform(.75, 1), rng.uniform(0, 180)
    mix = float(rng.choice([.5, 1., 2.])) if group == 'mixed' else 1.
    transform = v1.rot(-theta)
    widths = np.array([width, width*axis])
    info = dict(id=i, seed=seed, group=group, angle=angle, ratio=ratio, flux=flux,
                gap=gap, beta=beta, noise=noise, major=width, minor=width*axis,
                theta=theta, mix=mix, x=origin[0], y=origin[1],
                dx=offset[0], dy=offset[1])

    def profile(loc):
        scale = widths/(2*np.sqrt(2**(1/beta)-1))
        xy = np.stack([v1.ref.X-loc[0], v1.ref.Y-loc[1]]).reshape(2, -1)
        uv = transform @ xy / scale[:, None]
        psf = (1 + (uv**2).sum(axis=0))**(-beta)
        return psf.reshape(27, 27)/psf.sum()

    def frame(k):
        if k not in (0, 1, 2, 3):
            raise ValueError('invalid exposure')
        gen = np.random.default_rng([seed, k+1])
        signal = (0 if group == 'blank' else flux)*profile(origin)
        if group in ('sky', 'mixed') or (group == 'vanished' and k < 2):
            signal += flux/ratio*profile(origin+v1.rot((0, angle, -30, 90)[k]) @ offset)
        if group in ('fixed', 'mixed') or group == 'transient_'+'ABCD'[k]:
            signal += mix*flux/ratio*profile(origin+offset)
        return gen.poisson(100+signal)+gen.normal(900, noise, (27, 27))
    return info, frame, profile


def calibrate(images, noise):
    estimates = []
    for im in images:
        sd = np.sqrt(100+noise**2+np.maximum(im-1000,0))
        fit = least_squares(lambda p: ((v1.ref.model(p)-im)/sd).ravel(),
            [1000,.32,.32,0,im.max()-1000,0,0],
            jac=lambda p: v1.ref.model(p,True)/sd.reshape(-1,1), x_scale='jac',
            bounds=([900,.1,.1,-.5,0,-2,-2],[1100,1,1,.5,50000,2,2]))
        if not fit.success or fit.active_mask.any():
            raise ValueError('invalid calibration fit')
        estimates.append(fit.x[1:4])
    return np.median(estimates, axis=0), np.array(estimates)


def stars(info, profile):
    for k in range(5):
        rng = np.random.default_rng([info['seed'], 100+k])
        signal = 50000*profile(rng.uniform(-.5,.5,2))
        yield rng.poisson(100+signal)+rng.normal(900,info['noise'],(27,27))


def freeze(A,B,angle,noise,shape):
    raw, sha = v2.seal(A,B,angle,noise,shape)
    c = v2._check(raw,sha)
    d = dict(c, repeat_angle=90.)
    return {'C':(raw.decode(),sha), 'D':(v2._pack(d)[0].decode(),v2._pack(d)[1])}


def score(info, pair, C, D):
    out = {}
    for tag, pixels in [('C', C), ('D', D)]:
        raw, sha = pair[tag]
        result = v2.confirm(raw.encode(),sha,pixels)
        out[tag] = int(result['confirmed'])
        for m in ('single','fixed'):
            out[tag+'_'+m] = result['gains'].get(m)
    record = json.loads(pair['C'][0])
    if dict(record,repeat_angle=90.) != json.loads(pair['D'][0]):
        raise ValueError('changed prediction')
    q = record['v2']['sky']
    out['proposal'] = int(q['status']=='yes')
    out['error'] = None
    if out['proposal'] and info['group'] in ('sky','mixed'):
        p = json.loads(record['v1'])['joint']['fits'][q['model']]['p']
        truth = [info['x']+info['dx'],info['y']+info['dy']]
        out['error'] = float(np.linalg.norm(np.add(p[5:7],p[7:9])-truth))
    out['CD'] = out['C']*out['D']
    for rule in ('C','CD'):
        out[rule+'_hit'] = int(out[rule] and out['error'] is not None and out['error']<=1)
    return out


def run_one(job):
    folder, i = job
    info, frame, profile = scene(i)
    A,B = frame(0),frame(1)
    images = list(stars(info,profile))
    shape, estimates = calibrate(images,info['noise'])
    frozen = {name:freeze(A,B,info['angle'],info['noise'],s)
              for name,s in [('free',None),('cal',shape)]}
    frozen['estimates'] = estimates.tolist()
    raw = encode(frozen)
    path = folder/f'{i:04}.json'
    write(path,raw)
    C,D = frame(2),frame(3)
    sealed = v2._check(path.read_bytes(),digest(raw))
    width = 2*np.sqrt(2**(1/3)-1)/np.sqrt(shape[0]*shape[1])
    row = dict(info, sha=digest(raw), width_error=width/np.sqrt(info['major']*info['minor'])-1,
               pixels=digest(np.stack([A,B,C,D,*images]).tobytes()))
    for name in ('free','cal'):
        row.update({name+'_'+k:v for k,v in score(info,sealed[name],C,D).items()})
    return row


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    args.folder.mkdir()
    with ProcessPoolExecutor(args.workers) as pool:
        rows=list(pool.map(run_one,((args.folder,i) for i in range(N))))
    with (args.folder/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(len(rows),'fields')

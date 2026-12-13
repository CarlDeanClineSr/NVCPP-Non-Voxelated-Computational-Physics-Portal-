"""Fresh noise in A--E and calibration stars. Keep the selected geometries."""
from close_v24 import (selected, f, v, p, cal, np, det, GAPS, render, fit_abc,
                       assess, ProcessPoolExecutor, csv, Path, argparse)
from compare_close import gains

N_DRAWS = 32


def draw(job):
    i, rep, folder = job
    seed = 137260000 + i*100 + rep
    info, truth, _ = f.scene(i,'aligned')
    n = info['noise']
    stars = cal.stars(seed,n,truth)
    med = np.median([s['q'] for s in stars],axis=0)
    local = cal.estimate(stars,'local',p.ZERO)['q']
    grid = {dr: cal.estimate(stars,'bilinear',det.shift(4,dr))['q'] for dr in det.DIRECTIONS}
    records = []
    fitted = {}
    for gap in sorted(set(GAPS) | {float(info['gap'])}):
        frames = [render(info,truth,gap,k,noise_seed=seed)[0] for k in range(3)]
        fits = fit_abc(frames,info,med,local)
        fitted[str(gap)] = fits
    path = folder / f'{i}_{rep:02}.draw'
    sha = p.freeze_parameters(path,dict(seed=seed,stars=[s['q'] for s in stars],fits=fitted))
    sealed = p.read(path,sha)
    for label, fits in sealed['fits'].items():
        gap = float(label)
        failed = sum(not m['ok'] for s in fits.values() for m in s['fits'].values())
        fit = fits['abc']
        D = render(info,truth,gap,3,noise_seed=seed)[0]
        d = v.old.assess(fit,D,90,n)
        for dr, q in grid.items():
            delta = det.shift(4,dr)
            E = render(info,truth,gap,4,delta,noise_seed=seed)[0]
            call, e = assess(fit,d,E,delta,q,n)
            alt = gains(fit,E,delta,q,n)['track'] if fit['proposed'] else None
            records.append(dict(id=i,seed=seed,rep=rep,gap=gap,sweep=int(gap in GAPS),
                                original_gap=int(gap==info['gap']),direction=dr,
                                failed=failed,proposed=int(fit['proposed']),
                                D_pass=int(bool(d) and min(d.values())>10),
                                E_single=e.get('single'),E_fixed=e.get('fixed'),
                                call=call,E_track=alt,track=int(call and alt>10)))
    return records


def run(folder,workers):
    if not __debug__:
        raise ValueError('enable assertions')
    inputs = selected()
    folder.mkdir()
    jobs = [(i,rep,folder) for i in inputs for rep in range(N_DRAWS)]
    with (folder/'noise.csv').open('w',newline='') as out, ProcessPoolExecutor(workers) as pool:
        for k,rows in enumerate(pool.map(draw,jobs)):
            if k==0:
                w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
                w.writeheader()
            w.writerows(rows)
            if (k+1)%32==0:
                print(k+1, 'of', len(jobs), flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    run(args.folder,args.workers)

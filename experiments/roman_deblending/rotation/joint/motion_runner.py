"""V2.5 partial-motion runner. Defaults to the 12 paired pilot seeds."""
import joint_v25 as j
from joint_v25 import cal, det, v, p, np
import plan_motion as plan
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import csv
import io
import json
import platform
import scipy
import time

ROOT = Path(__file__).resolve().parent
SCHEDULE = ROOT / 'motion_schedule.csv'
SCHEDULE_SHA = '06ee6d29082b4b01c9eef47275939b7549e00b77f54a373aa57c64a7ebb1c31f'
# Balance all six grid factors marginally and include six sky and six mixed positives.
PILOT = (0,20,31,3,53,62,44,52,107,79,85,106)
PILOT_START = 150269000
SECTIONS = [('regional','center')] + [(r,s) for r in plan.REGIMES for s in plan.SITES
                                      if (r,s)!=('regional','center')]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def schedule(path=SCHEDULE):
    raw=path.read_bytes()
    require(p.digest(raw)==SCHEDULE_SHA,'motion schedule digest changed')
    result=[]
    for block,r in enumerate(csv.DictReader(io.StringIO(raw.decode('utf-8')))):
        for k in ('shift','x','y','first_seed','fields'):
            r[k]=int(r[k])
        for k in ('E_x','E_y','fraction','nominal_gap'):
            r[k]=float(r[k]) if r[k] else None
        result.append(dict(r,block=block))
    plan.verify(result)
    require([dict(row,block=i) for i,row in enumerate(plan.rows())]==result,
            'schedule and plan disagree')
    return result


def identity(i,full):
    if full:
        require(i in range(216),'development ID out of bounds')
        return plan.START+i,i%108
    require(i in range(len(PILOT)),'pilot ID out of bounds')
    return PILOT_START+i,PILOT[i]


def stretched(q):
    # Eigenvalues of the precision matrix increase as squared widths decrease.
    a,b,h,beta=q
    T=np.array([[a,h],[0,b]])
    eig,U=np.linalg.eigh(T.T@T)
    B=np.linalg.cholesky((U*(eig*np.array([1/1.4**2,1.4**2])))@U.T).T
    return np.array([B[0,0],B[1,1],B[0,1],beta])


def scene(i,regime,site,full=False):
    seed,idx=identity(i,full)
    gap,angle,ratio,beta,flux,n=v.GRID[idx]
    rng=np.random.default_rng(seed)
    center=rng.uniform(-.4,.4,2)
    offset=v.rot(rng.uniform(0,360)) @ [gap,0]
    width,axis,theta=rng.uniform(2.7,3.8),rng.uniform(.8,.97),rng.uniform(0,180)
    origin=np.array(plan.SITES[site],float)
    scale=plan.REGIMES[regime]
    positive=('sky','mixed')[idx.bit_count()%2]
    info=dict(id=i,seed=seed,cell=idx,site=site,regime=regime,origin=origin,
              center=center,offset=offset,gap=gap,angle=angle,ratio=ratio,beta=beta,
              flux=flux,noise=n,positive=positive,width=width,axis=axis,theta=theta)

    def truth(point):
        x,y=np.asarray(point)/16*scale
        b=beta+.26*x-.13*y
        R=v.rot(-theta-18*y)
        widths=width*np.array([1+.08*x,axis*(1-.05*y)])
        T=np.linalg.cholesky(R.T@np.diag(4*(2**(1/b)-1)/widths**2)@R).T
        return np.array([T[0,0],T[1,1],T[0,1],b])

    initial=truth(origin)
    def frame(kind,k,delta=p.ZERO,fraction=0.):
        require(k in range(5) and (k==4 or not np.any(delta)),'only E translates')
        require(kind in (*plan.FAMILIES,'positive','independent','persistent','alias'),
                'unknown case')
        require(fraction in (0,.25,.375,.5,.625,.75,1) and
                (not fraction or (k==4 and kind in plan.FAMILIES)), 'invalid fraction')
        roll=(0,angle,-30,90,-90)[k]
        primary,sky,fixed,_=det.positions(center,offset,delta,roll,width)
        optical=truth(origin+delta)
        signal=flux*det.profile(primary,optical)
        other=flux/ratio
        loc,q=sky,optical
        if kind=='persistent':
            loc,q=fixed,initial
        elif k>=2 and kind in (*plan.FAMILIES,'independent'):
            r=np.random.default_rng([seed,300+k])
            q=initial.copy()
            if kind=='independent':
                loc=center+v.rot(r.uniform(0,360))@[r.uniform(2,9),0]
            else:
                base=center+v.rot(.75*roll if kind=='partial_roll' else roll)@offset
                loc=base+fraction*delta+v.rot(r.uniform(0,360))@[.3,0]
                if kind=='elongated':
                    q=stretched(q)
                if kind=='faint_wide':
                    other*=.5
                    q[:3]/=1.2
                if kind=='bright_narrow':
                    other*=1.5
                    q[:3]/=.8
        psf=det.profile(loc,q)
        require(abs(psf.sum()-1)<1e-12 and psf.min()>=0,'invalid normalized profile')
        signal+=other*psf
        if kind=='positive' and positive=='mixed':
            signal+=other*det.profile(fixed,initial)
        gen=np.random.default_rng([seed,1+k])
        obs=det.crop(gen.poisson(100+signal)+gen.normal(900,n,signal.shape),delta)
        return obs,dict(loc=loc,sky=sky,q=q,flux=other,primary=primary)
    return info,truth,frame


def digest_file(path):
    import hashlib
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def seal(path,raw):
    # A partially written field can be replayed. Never replace differing evidence.
    if path.exists():
        require(path.read_bytes()==raw,'conflicting checkpoint '+path.name)
    else:
        v.write(path,raw)
    return p.digest(raw)


def calibration(job):
    folder,i,regime,full=job
    meta,truth,_=scene(i,regime,'center',full)
    path=folder/f'{i:03}_{regime}.cal'
    stars=cal.stars(meta['seed'],meta['noise'],truth)
    require(len(stars)==6 and all(np.isfinite(s['cov']).all() for s in stars),
            'invalid calibration')
    return seal(path,p.pack(stars))


def estimate(stars,point):
    result=cal.estimate(stars,'bilinear',point)
    w=result['weights']
    require(w.min()>=0 and abs(w.sum()-1)<1e-12 and
            np.allclose(w@cal.SITES,point,atol=1e-12) and
            np.isfinite(result['sd']).all(),'unstable interpolation')
    return result


def build_fit(meta,frame,stars,blocks,cal_sha):
    n,a=meta['noise'],meta['angle']
    med=np.median([s['q'] for s in stars],axis=0)
    origin=meta['origin']
    center=estimate(stars,origin)
    if meta['site']=='center':
        require(np.array_equal(center['q'],cal.estimate(stars,'local',origin)['q']),
                'center mismatch')
    grid,cases,starts={},{},{}
    for b in blocks:
        delta=det.shift(b['shift'],b['direction'])
        point=origin+delta
        key=f"{b['shift']}_{b['direction']}"
        if key not in grid:
            require(np.allclose(point,[b['E_x'],b['E_y']],rtol=0,atol=1e-9),'wrong E site')
            grid[key]=estimate(stars,point)
        kind=b['kind']
        if kind in cases:
            continue
        A,B,C=[frame(kind,k)[0] for k in range(3)]
        initial=p.digest(np.stack([A,B]).tobytes())
        if initial not in starts:
            starts[initial]=v.decide(v.old.fit_ab(A,B,a,n,med[:3],med[3]),a,med[3])
        abc=v.abc(A,B,C,a,n,center['q'],starts[initial])
        cases[kind]=dict(fit=abc,start=initial,pixels=p.digest(np.stack([A,B,C]).tobytes()))
    return dict(meta=meta,cal_sha=cal_sha,center=center,grid=grid,starts=starts,cases=cases)


def scores(locked,sha,meta,truth,frame,blocks):
    n=meta['noise']
    frozen={}
    for kind,case in locked['cases'].items():
        fit=case['fit']
        D=frame(kind,3)[0]
        d=v.old.assess(fit,D,90,n)
        z=np.array(fit['fits'][fit['template']]['p'])
        error=np.linalg.norm(z[5:7]+z[7:9]-(meta['center']+meta['offset']))
        frozen[kind]=(fit,d,p.digest(D.tobytes()),z,error)
        if kind=='positive' and meta['positive']=='sky':
            alias=np.stack([frame('alias',k)[0] for k in range(3)])
            require(p.digest(alias.tobytes())==case['pixels'] and
                    np.array_equal(frame('alias',3)[0],D),'alias mismatch in A-D')
    for b in blocks:
        kind=b['kind']
        fit,d,dh,z,error=frozen[kind]
        delta=det.shift(b['shift'],b['direction'])
        E,aux=frame(kind,4,delta,b['fraction'] or 0.)
        grid=locked['grid'][f"{b['shift']}_{b['direction']}"]
        q=np.array(grid['q'])
        eh=p.digest(E.tobytes())
        decision=j.confirm(fit,d,E,delta,q,n)
        require(p.digest(E.tobytes())==eh,'E modified')
        require(all(decision[name]<=decision['base'] for name in j.RULES),'created a call')
        alias=kind=='positive' and meta['positive']=='sky'
        if alias:
            mimic=frame('alias',4,delta)[0]
            resp=j.confirm(fit,d,mimic,delta,q,n)
            require(np.array_equal(mimic,E) and all(resp[key]==decision[key] for key in j.RULES),
                    'alias call mismatch')
        target=z[5:7]+v.rot(-90)@z[7:9]+delta
        injected=np.linalg.norm(aux['loc']-aux['sky'])
        estimated=grid['optics'][0]
        actual=cal.optics(truth(meta['origin']+delta))[0]
        yield dict(id=meta['id'],seed=meta['seed'],cell=meta['cell'],positive=meta['positive'],
                   gap=meta['gap'],angle=meta['angle'],ratio=meta['ratio'],noise=n,
                   **{k:b[k] for k in ('block','arm','site','regime','kind','direction','shift',
                                      'fraction','nominal_gap','x','y','E_x','E_y')},
                   dx=delta[0],dy=delta[1],source_x=aux['loc'][0],source_y=aux['loc'][1],
                   source_flux=aux['flux'],injected_gap=injected,fit_gap=np.linalg.norm(aux['loc']-target),
                   fwhm=estimated,true_fwhm=actual,normalized_gap=injected/estimated,
                   sha=sha,D_hash=dh,E_hash=eh,template=fit['template'],error=error,
                   proposed=int(fit['proposed']),D_pass=int(bool(d) and min(d.values())>10),
                   D_single=d.get('single'),D_fixed=d.get('fixed'),alias=int(alias),**decision)


def chunk(job):
    folder,i,regime,site,blocks,cal_sha,full=job
    prefix=folder/f'{i:03}_{regime}_{site}'
    fitpath=prefix.with_suffix('.fit')
    data=prefix.with_suffix('.csv.gz')
    marker=prefix.with_suffix('.done')
    if marker.exists():
        receipt=json.loads(marker.read_bytes())
        require(receipt==[cal_sha,digest_file(fitpath),digest_file(data)],'bad checkpoint')
        return prefix.name
    stars=p.read(folder/f'{i:03}_{regime}.cal',cal_sha)
    for star in stars:
        star["cov"]=np.asarray(star["cov"])
    meta,truth,frame=scene(i,regime,site,full)
    sha=seal(fitpath,p.pack(build_fit(meta,frame,stars,blocks,cal_sha)))
    locked=p.read(fitpath,sha)
    before=p.pack(locked)
    buf=io.StringIO()
    for index,row in enumerate(scores(locked,sha,meta,truth,frame,blocks)):
        if not index:
            writer=csv.DictWriter(buf,fieldnames=list(row),lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)
    require(before==p.pack(locked) and digest_file(fitpath)==sha,'mutated fit')
    rows_sha=seal(data,j.gzip.compress(buf.getvalue().encode(),mtime=0))
    seal(marker,json.dumps([cal_sha,sha,rows_sha]).encode())
    return prefix.name


def collect(folder,jobs,full):
    counts=dict(views=0,aliases=0,retained=0,failed=0,failed_starts=0)
    failures=[]
    tmp=folder/'views.csv.part'
    with tmp.open('wb') as out:
        header=None
        for _,i,r,s,blocks,cal_sha,_ in jobs:
            prefix=folder/f'{i:03}_{r}_{s}'
            token,sha,h=json.loads(prefix.with_suffix('.done').read_bytes())
            require(token==cal_sha and digest_file(prefix.with_suffix('.csv.gz'))==h,
                    'block receipt mismatch')
            obj=p.read(prefix.with_suffix('.fit'),sha)
            fits=list(obj['starts'].items())+[(k,w['fit']) for k,w in obj['cases'].items()]
            for tag,fit in fits:
                for m,model in fit['fits'].items():
                    counts['retained']+=1
                    counts['failed_starts']+=model.get('failed_starts',0)
                    require(np.isfinite([*model['p'],model['bic']]).all(),'nonfinite fit')
                    if not model['ok']:
                        counts['failed']+=1
                        failures.append((prefix.name,tag,m))
            raw=j.gzip.decompress(prefix.with_suffix('.csv.gz').read_bytes())
            head,body=raw.split(b'\n',1)
            if header is None:
                header=head
                out.write(head+b'\n')
            require(head==header,'header mismatch')
            records=list(csv.DictReader(io.StringIO(raw.decode())))
            require(len(records)==len(blocks),'missing records')
            for row,b in zip(records,blocks):
                require(int(row['block'])==b['block'] and int(row['id'])==i and
                        row['sha']==sha and int(row['seed'])==identity(i,full)[0],
                        'wrong field or schedule')
                counts['views']+=1
                counts['aliases']+=int(row['alias'])
            out.write(body)
    require(counts['views']==(425088 if full else 47232),'incomplete schedule')
    counts['decisions']=counts['views']*len(j.RULES)
    counts['failure_records']=failures
    if (folder/'views.csv').exists():
        require(digest_file(tmp)==digest_file(folder/'views.csv'),'changed assembled table')
    tmp.replace(folder/'views.csv')
    seal(folder/'counts.json',(json.dumps(counts,indent=2)+'\n').encode())
    sums=''.join(f'{digest_file(path)}  {path.name}\n' for path in sorted(folder.iterdir())
                 if path.name!='SHA256SUMS' and not path.name.endswith('.part'))
    seal(folder/'SHA256SUMS',sums.encode())
    print(counts,flush=True)
    require(counts['failed']<.005*counts['retained'],'retained fit failure gate')


def run(folder,workers,full=False,resume=False):
    t0=time.monotonic()
    blocks=schedule()
    files=['motion_runner','plan_motion','joint_v25','joint_v24','calibration_v24',
           'displacement_v24','joint_v23','joint_v22','joint_v21','joint_v2','joint_fit',
           'fine_v24','compare_close','compare_v2','../rotation']
    config=dict(mode='development' if full else 'pilot',schedule=SCHEDULE_SHA,
                source={m:digest_file(ROOT/(m+'.py')) for m in files},
                python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    if resume:
        require((folder/'run.json').is_file(),'missing run configuration')
    else:
        folder.mkdir()
    seal(folder/'run.json',(json.dumps(config,indent=2)+'\n').encode())
    ids=range(216 if full else len(PILOT))
    jobs=[]
    groups={}
    for b in blocks:
        groups.setdefault((b['regime'],b['site']),[]).append(b)
    catalogs={}
    with ProcessPoolExecutor(workers) as pool:
        for regime,site in SECTIONS:
            if regime not in catalogs:
                catalogs[regime]=list(pool.map(calibration,[(folder,i,regime,full) for i in ids]))
            batch=[]
            for i in ids:
                subset=[b for b in groups[regime,site] if not full or
                        b['first_seed']<=plan.START+i<b['first_seed']+b['fields']]
                batch.append((folder,i,regime,site,subset,catalogs[regime][i],full))
            completed=list(pool.map(chunk,batch))
            require(len(set(completed))==len(ids),'duplicate chunk')
            jobs.extend(batch)
            print(regime,site,'complete',round(time.monotonic()-t0,2),'s',flush=True)
    collect(folder,jobs,full)
    print('total seconds',round(time.monotonic()-t0,3),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=8)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--full-development',action='store_true',
                        help='explicitly opt into the separate development grid')
    args=parser.parse_args()
    run(args.folder,args.workers,args.full_development,args.resume)

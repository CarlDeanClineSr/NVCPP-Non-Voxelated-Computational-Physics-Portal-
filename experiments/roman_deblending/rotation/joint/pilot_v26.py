"""Disposable V2.6 runner, isolated from full grids."""
import motion_runner as r
from motion_runner import v,p,np,j,cal,det,require,Path
import proposal_v26 as engine
from verify_v26 import check
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
import sys,csv,json,time,io

def one(job):
    folder,b=job
    i=b['id']
    name=f'{i:02}'
    kind=b['kind']
    with patch.object(r,'identity',return_value=(b['seed'],b['cell'])):
        meta,truth,frame=r.scene(i,b['regime'],b['site'])
    n,a=meta['noise'],meta['angle']
    origin=meta['origin']
    stars=cal.stars(b['seed'],n,truth)
    center=r.estimate(stars,origin)
    med=np.median([s['q'] for s in stars],axis=0)
    abc=np.stack([frame(kind,t)[0] for t in range(3)])
    grid={d:r.estimate(stars,origin+det.shift(4,d)) for d in det.DIRECTIONS}
    sha=r.seal(folder/(name+'.input'),p.pack(dict(meta=meta,abc=abc,stars=stars,center=center,grid=grid)))
    allrows=[]
    prior=None
    raw={}
    for limit in (120,480):
        obj=engine.trial(abc,a,n,center,med,limit,prior)
        obj['input']=sha
        path=folder/f'{name}_{limit}.fit'
        token=r.seal(path,p.pack(obj))
        obj=p.read(path,token)
        ab=list(obj['start']['fits'].values())
        ab_bad=any(not m['ok'] or m['steps']>=limit for m in ab)
        if not ab_bad:prior=obj['start']
        if limit==120:
            raw['D']=frame(kind,3)[0]
            for d in grid:
                for f in ((0,.25,.375,.5,.625,.75,1) if kind in r.plan.FAMILIES else (0,)):
                    raw[f'{d}_{f}']=frame(kind,4,det.shift(4,d),f)[0]
            pixelsha=r.seal(folder/(name+'.pixels'),p.pack(raw))
        residuals={}
        for label,item in obj['arms'].items():
            fit=item['fit']
            for m,z in fit['fits'].items():
                residuals[label+m]=abc-np.stack([v.image(np.array(z['p']),m,t,beta=fit['beta']) for t in (0,a,-30)])
            D=v.old.assess(fit,raw['D'],90,n)
            z=np.array(fit['fits'][fit['template']]['p'])
            error=np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset'])
            bad=ab_bad or any(not obj['bank'][h][k][m]['ok'] or obj['bank'][h][k][m]['calls']>=limit
                              for m,ids in item['indices'].items() for h,k in enumerate(ids))
            for key,E in raw.items():
                if key=='D':continue
                d,f=key.split('_')
                scores=j.confirm(fit,D,E,det.shift(4,d),grid[d]['q'],n)
                require(all(scores[t]<=scores['base'] for t in j.RULES),'created call')
                invalid=fit['proposed'] and not np.isfinite([*D.values(),*[scores[k] for k in
                           ('E_single','E_fixed','local','swapped','track')]]).all()
                row=dict(**b,scene=meta['positive'] if kind=='positive' else kind,arm=label,
                         limit=limit,direction=d,fraction=f,status=item['decision']['sky']['status'],
                         reason=item['decision']['reason'],bad=int(bad),invalid=int(invalid),
                         eligible=int(bad or invalid or not fit['proposed']),error=error,
                         D_single=D.get('single'),D_fixed=D.get('fixed'),**scores,seal=token,pixels=pixelsha)
                if limit==120 or (label,key) in retries:allrows.append(row)
        require(p.digest(p.pack(obj))==token and p.digest(p.pack(raw))==pixelsha,'mutated inputs')
        r.seal(folder/f'{name}_{limit}.residuals',p.pack(residuals))
        if limit==120:
            retries={(x['arm'],x['direction']+'_'+x['fraction']) for x in allrows if x['eligible']}
            if not retries:break
    return allrows

def run(folder,workers):
    data=check(Path(__file__).with_name('pilot_v26.csv'))
    folder.mkdir()
    with ProcessPoolExecutor(workers) as pool:
        rows=[z for batch in pool.map(one,[(folder,b) for b in data]) for z in batch]
    primary=[x for x in rows if x['limit']==120]
    keys=lambda xs:{(x['id'],x['direction'],x['fraction'],x['arm']) for x in xs}
    retry=[x for x in rows if x['limit']==480]
    require(len(keys(primary))==len(primary)==1920 and len(keys(retry))==len(retry)
            and keys(retry)==keys(x for x in primary if x['eligible']),'incomplete')
    with (folder/'scores.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (folder/'SHA256SUMS').write_text(''.join(f'{r.digest_file(f)}  {f.name}\n' for f in sorted(folder.iterdir())))
    print(len(primary),len(retry))
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]))

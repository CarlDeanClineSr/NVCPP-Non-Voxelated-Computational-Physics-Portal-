"""Replay sealed synthetic fits across the complete displacement grid."""
from full_v24 import *
import time
MODES=('matched','regional')
SHIFTS=[(d,dr,det.shift(d,dr)) for d in det.DISTANCES for dr in det.DIRECTIONS]


def score(folder,i):
    path=folder/f'{i:04}.fit'
    data=p.read(path,path.with_suffix('.sha').read_text())
    ab=json.loads(gzip.decompress(path.with_suffix('.ab').read_bytes()))
    info=data['info']
    assert ab['v2']==data['v2']
    n=info['noise']
    rows=[]
    for mode in MODES:
        _,truth,frame=scene(i,mode=='regional')
        x=data[mode]
        assert all(ab[mode][name]==x[name] for name in ab[mode])
        for star in x["stars"]:
            star["cov"]=np.array(star["cov"])
        C,D=frame(2),frame(3)
        base=dict(id=i,mode=mode,kind=info['kind'],noise=n,angle=info['angle'],beta=info['beta'],
                  gap=info['gap'],ratio=info['ratio'],flux=info['flux'])
        def error(f):
            pt=np.array(f['fits'][f['template']]['p'])
            return float(np.linalg.norm(pt[5:7]+pt[7:9]-np.add(info['center'],info['offset'])))
        for key,f in [('v2',data['v2']),('v22',x['v22'])]:
            c=v.old.assess(f,C,-30,n)
            d=v.old.assess(f,D,90,n)
            base[key]=int(p.evaluate_decision(c,d))
            base[key+'err']=error(f)
            for tag,g in [('C',c),('D',d)]:
                for m in v.v2.NULLS:
                    base[key+tag+m]=g.get(m)
        cache={}
        for dist,direction,s in SHIFTS:
            if dist==0 and cache:
                rows.extend([dict(row,direction=direction) for row in cache.values()])
                continue
            E=frame(4,s)
            esha=p.digest(E.tobytes())
            real=cal.optics(truth(s))
            for m in cal.METHODS:
                f=x['local' if m=='bilinear' else m]
                est=cal.estimate(x['stars'],m,s)
                diff=est['optics']-real
                diff[0]/=real[0]
                diff[2]=(diff[2]+90)%180-90
                d=v.old.assess(f,D,90,n)
                e=p.confirm_E(f,E,s,est['q'],n)
                row=dict(base,method=m,distance=dist,direction=direction,dx=s[0],dy=s[1],
                         Q=dist/est['optics'][0],E_sha=esha,pre=int(f['proposed']),
                         err=error(f),D=int(bool(d) and min(d.values())>10),
                         DE=int(p.evaluate_decision(d,e)))
                for tag,g in [('D',d),('E',e)]:
                    for null in v.v2.NULLS:
                        row[tag+null]=g.get(null)
                for k,label in enumerate(('width','ellipticity','orientation','wing')):
                    row[label]=diff[k]
                    row[label+'_sd']=est['sd'][k]
                if not dist:
                    cache[m]=row
                rows.append(row)
    return rows


def save(job):
    folder,i=job
    while not (folder/f'{i:04}.sha').exists():
        time.sleep(.5)
    rows=score(folder,i)
    assert len(rows)==448
    raw=p.pack(rows)
    v.write(folder/f'{i:04}.log',raw)


if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(save,((Path(sys.argv[1]),i) for i in range(N))))

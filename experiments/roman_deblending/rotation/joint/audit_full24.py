"""Verify all records and reduce into paired per-direction counts and optical summaries."""
from score_full24 import *
from collections import defaultdict
from statistics import median


def audit(folder):
    groups=defaultdict(list)
    failed=total=0
    hashes=[]
    for i in range(N):
        path=folder/f'{i:04}.fit'
        raw=path.with_suffix('.log').read_bytes()
        rows=json.loads(gzip.decompress(raw))
        for ext in ('ab','fit','log','sha'):
            name=path.with_suffix('.'+ext)
            hashes.append(p.digest(name.read_bytes())+'  '+name.name)
        assert len(rows)==448 and len({(r['mode'],r['method'],r['distance'],r['direction']) for r in rows})==448
        x=p.read(path,path.with_suffix('.sha').read_text())
        fits=[x['v2']]+[x[m][f] for m in MODES for f in ('v22','global','idw','local')]
        for fitrec in fits:
            for z in fitrec['fits'].values():
                total+=1
                failed+=int(not z['ok'])
                assert np.isfinite([z['bic'],*z['p']]).all()
        for r in rows:
            assert r['id']==i and r['kind']==x['info']['kind']
            assert all(np.isfinite(val) for val in r.values() if isinstance(val,float))
            for tag in ('D','E'):
                ok=int(all(r[tag+k]!=None and r[tag+k]>10 for k in ('fixed','single')))
                assert r[tag if tag=='D' else 'DE']==(ok if tag=='D' else ok*r['D'])
            groups[r['mode'],r['method'],r['distance'],r['direction']].append(
                (r['kind'],r['v2'],r['v22'],r['D'],r['DE'],r['v2err'],r['v22err'],r['err'],
                 r['width'],r['ellipticity'],r['orientation'],r['wing'],r['Q']))
    print('failed',failed,'fits',total)
    (folder/'SHA256SUMS').write_text('\n'.join(hashes)+'\n')
    output=[]
    for (mode,m,d,dr),batch in groups.items():
        assert len(batch)==1200
        local=groups[mode,'local',d,dr]
        r=dict(mode=mode,method=m,distance=d,direction=dr)
        for kind in GROUPS+('stress',):
            sub=[(x,y) for x,y in zip(batch,local) if x[0]==kind]
            assert len(sub)==(120 if kind=='stress' else 108)
            positive=kind in ('sky','mixed','stress')
            def passed(x,k):
                return int(x[k] and (not positive or x[min(7,4+k)]<=1))
            for label,k in [('v2',1),('v22',2),('v23',3),('v24',4)]:
                r[kind+'_'+label]=sum(passed(y if k==3 else x,k) for x,y in sub)
            for label,k in [('v22',2),('v23',3)]:
                delta=[passed(x,4)-passed(y if k==3 else x,k) for x,y in sub]
                r[kind+'_gain_'+label]=delta.count(1)
                r[kind+'_loss_'+label]=delta.count(-1)
        for k,label in enumerate(('width','ellipticity','orientation','wing','Q'),8):
            r[label]=median(abs(x[k]) for x in batch)
        output.append(r)
    with (folder/'directions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(output[0]))
        w.writeheader()
        w.writerows(output)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    audit(Path(sys.argv[1]))

"""Recompute weighted proposal comparisons and confirmation records from sealed files."""
import motion_runner as r
from motion_runner import np,v,p,j,det,Path
import sys,csv,json
from collections import Counter
from verify_v26 import check

def read(path):
    return p.read(path,r.digest_file(path))

def audit(folder):
    if not __debug__:raise RuntimeError('enable assertions')
    hashes={line.split()[1]:line.split()[0] for line in (folder/'SHA256SUMS').read_text().splitlines()}
    assert set(hashes)=={f.name for f in folder.iterdir()}-{'SHA256SUMS'}
    for name,h in hashes.items():assert r.digest_file(folder/name)==h
    with (folder/'scores.csv').open() as stream:rows=list(csv.DictReader(stream))
    index={(int(x['id']),int(x['limit']),x['arm'],x['direction'],x['fraction']):x for x in rows}
    assert len(index)==len(rows)
    count=Counter()
    for b in check(Path(__file__).with_name('pilot_v26.csv')):
        i=b['id']
        stem=f'{i:02}'
        data=read(folder/(stem+'.input'))
        meta=data['meta']
        assert meta['seed']==b['seed']
        raw=read(folder/(stem+'.pixels'))
        n=meta['noise']
        for limit in [120,480]:
            path=folder/f'{stem}_{limit}.fit'
            if not path.exists():
                assert limit==480
                continue
            rec=read(path)
            assert rec['input']==hashes[stem+'.input']
            nodes,w=np.array(rec['nodes']),np.array(rec['weights'])
            assert nodes.shape==(9,4) and np.allclose(w,[.2]+[.1]*8)
            assert np.allclose(np.cov(nodes.T,aweights=w,ddof=0),data['center']['cov'])
            assert all(len(group)==13 for group in rec['bank'])
            retained=set()
            for arm,item in rec['arms'].items():
                fit=item['fit']
                for m,model in fit['fits'].items():
                    values=[]
                    for h,group in enumerate(rec['bank'][:9 if arm in ('B','C') else 1]):
                        choices=[(not x[m]['ok'],x[m]['bic'],idx) for idx,x in
                                 enumerate(group[:13 if arm in ('A','C') else 1])]
                        fail,bic,k=min(choices)
                        assert item['indices'][m][h]==k
                        values.append(bic)
                        retained.add((h,k,m))
                    floor=min(values)
                    score=floor if len(values)==1 else floor-2*np.log(w@np.exp((floor-np.array(values))/2))
                    assert abs(score-model['bic'])<1e-8
                assert v.v2.decide(fit,meta['angle'])==item['decision']
                D=v.old.assess(fit,np.array(raw['D']),90,n)
                for key,im in raw.items():
                    if key=='D':continue
                    dr,f=key.split('_')
                    if limit==480 and not int(index[i,120,arm,dr,f]['eligible']):continue
                    row=index[i,limit,arm,dr,f]
                    assert row['seal']==hashes[path.name] and row['pixels']==hashes[stem+'.pixels']
                    result=j.confirm(fit,D,np.array(im),det.shift(4,dr),np.array(data['grid'][dr]['q']),n)
                    for k,val in {**result,'D_single':D.get('single'),'D_fixed':D.get('fixed')}.items():
                        assert row[k]==('' if val is None else str(val))
                    assert row['status']==item['decision']['sky']['status']
                    count[str(limit)+'_rows']+=1
            if limit==120:
                models=list(rec['start']['fits'].values())+[rec['bank'][h][k][m] for h,k,m in retained]
                count['retained']+=len(models)
                count['failed']+=sum(not m['ok'] for m in models)
                count['trial_failures']+=sum(not m['ok'] for g in rec['bank'] for t in g for m in t.values())
                count['ab_failed_starts']+=sum(m.get('failed_starts',0) for m in rec['start']['fits'].values())
    assert count['120_rows']==1920 and count['480_rows']==len(rows)-1920
    assert count['failed']<.005*count['retained']
    print(dict(count),len(hashes)+1,'files')
    for label in ('V25','A','B','C'):
        data=[x for x in rows if x['arm']==label and x['limit']=='120']
        print(label,'proposals',[(kind,sorted({int(x['id']) for x in data if (x['kind']=='positive')==kind and x['status']=='yes'})) for kind in [True,False]])
        for rule in j.RULES:
            print(rule,sum(int(x[rule]) for x in data if x['kind']=='positive' and float(x['error'])<=1),
                  sum(int(x[rule]) for x in data if x['kind']!='positive'),end=' | ')
        print()
    print('changed on retry',sum(x[k]!=index[int(x['id']),120,x['arm'],x['direction'],x['fraction']][k]
        for x in rows if x['limit']=='480' for k in j.RULES))
if __name__=='__main__':audit(Path(sys.argv[1]))

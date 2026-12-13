"""Pinned schedule checks independent of generator."""
from pathlib import Path
import hashlib,csv,sys
from collections import Counter
from itertools import product

def check(path,full=False):
    path=Path(path)
    expected=('c9f9598183188d38e835b32adce75e90cb7992a98e6d999311f95f276f46d1e2',
              '28a5994f89caaa830bb7ea723c9c686822af1ca6bdd57085a65e191bf1f61f1a')[full]
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('changed schedule')
    with path.open() as stream:data=list(csv.DictReader(stream))
    sites=list(product(['center','mid','edge','corner'],['flat','regional','steep']))
    if Counter((x['site'],x['regime']) for x in data)!=Counter(dict.fromkeys(sites,328 if full else 2)):
        raise ValueError('site imbalance')
    if full:
        import plan_motion as plan
        for b in data:
            for k in ('shift','x','y','first_seed','fields'):b[k]=int(b[k])
            for k in ('fraction','nominal_gap','E_x','E_y'):b[k]=float(b[k]) if b[k] else None
            if b['first_seed']!=150270000+108*(b['kind']!='positive'):raise ValueError('seed')
        plan.verify([dict(b,first_seed=b['first_seed']-10000) for b in data])
    else:
        for i,b in enumerate(data):
            for k in ('id','seed','cell'):b[k]=int(b[k])
            if b['id']!=i or b['seed']!=150279000+i or b['cell'] not in range(108):raise ValueError('ID')
        if len({b['cell'] for b in data})!=24 or sum(b['cell'].bit_count()%2 for b in data[:12])!=6:
            raise ValueError('cell imbalance')
    return data

if __name__=='__main__':
    print(len(check(sys.argv[1],len(sys.argv)>2)),'verified records')

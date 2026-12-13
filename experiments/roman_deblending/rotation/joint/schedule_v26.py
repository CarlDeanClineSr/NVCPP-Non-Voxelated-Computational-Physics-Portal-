"""Disposable V2.6 pilot and optional full development geometry only."""
import csv,sys
from pathlib import Path
from plan_motion import rows as motion

CELLS=(0,20,31,3,53,62,44,52,107,79,85,106,4,8,10,11,16,18,22,42,80,58,68,92)
KINDS=['positive']*12+['persistent','independent','jitter','elongated','bright_narrow','partial_roll',
                        'positive','positive','positive','faint_wide','jitter','independent']

def pilot():
    for i,(cell,kind) in enumerate(zip(CELLS,KINDS)):
        yield dict(id=i,seed=150279000+i,cell=cell,kind=kind,
                   site=('center','mid','edge','corner')[i%4],
                   regime=('regional','flat','steep')[i//8],
                   group=('ordinary','control','stress')[0 if i<12 else 1 if i<18 else 2])

def full():
    for row in motion():
        yield dict(row,first_seed=row['first_seed']+10000)

def write(path,data):
    data=list(data)
    with Path(path).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(data)

if __name__=='__main__':
    write(sys.argv[1],pilot() if len(sys.argv)==2 else {'--full-grid':full}[sys.argv[2]]())

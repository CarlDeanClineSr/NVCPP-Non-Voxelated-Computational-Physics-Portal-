"""Paired 24-field development challenge with fresh random streams."""
from pathlib import Path
import csv,hashlib,sys
import schedule_v26 as base
from verify_v26 import check as original

ROOT=Path(__file__).resolve().parent
FIRST=150281000
def rows():
    return [dict(b,seed=FIRST+b['id']) for b in base.pilot()]

def check(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=PIN:
        raise ValueError('wrong V2.6.1 pilot schedule')
    with open(path) as source:
        actual=list(csv.DictReader(source))
    parent=original(ROOT/'pilot_v26.csv')
    expected=[dict(b,seed=FIRST+i) for i,b in enumerate(parent)]
    if actual!=[{k:str(v) for k,v in b.items()} for b in expected] or rows()!=expected:
        raise ValueError('pilot scene changed')
    return expected

PIN='36318bb6de9c8476b6415d1f4f7c1857ee940bf5a75920570f0251317e0bd82c'
if __name__=='__main__':
    base.write(sys.argv[1],rows())
    print(len(check(sys.argv[1])),PIN)

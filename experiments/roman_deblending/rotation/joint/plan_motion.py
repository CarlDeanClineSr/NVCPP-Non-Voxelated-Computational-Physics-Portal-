"""Geometry-only V2.5 plan. No fitting, image generation or data inputs."""
from pathlib import Path
import csv
import hashlib
import itertools
import math
import sys

SITES = {'center':(0,0), 'mid':(6,4), 'edge':(11,0), 'corner':(11,8)}
REGIMES = {'flat':0., 'regional':1., 'steep':1.45}
DIRECTIONS = ('E','NE','N','NW','W','SW','S','SE')
FAMILIES = ('jitter','elongated','faint_wide','bright_narrow','partial_roll')
START = 150260000


def rows():
    # One row is one block of 108 paired field IDs, shared by all rules.
    for site, regime, direction in itertools.product(SITES,REGIMES,DIRECTIONS):
        x,y = SITES[site]
        angle = math.radians(45*DIRECTIONS.index(direction))
        blocks = [('primary',4,k,None) for k in ('positive','independent','persistent')]
        blocks += [('primary',4,k,m/8) for k in FAMILIES for m in (0,2,3,4,5,6,8)]
        blocks += [('offset',2,'jitter',m/8) for m in (0,2,4)]
        for arm,d,k,f in blocks:
            u,v = x+d*math.cos(angle),y+d*math.sin(angle)
            yield dict(arm=arm,site=site,regime=regime,direction=direction,shift=d,
                       kind=k,fraction=f,x=x,y=y,E_x=round(u,10),E_y=round(v,10),
                       nominal_gap=None if f is None else (1-f)*d,
                       first_seed=START if k=='positive' else START+108,fields=108)


def verify(data):
    def check(ok):
        if not ok:
            raise ValueError('invalid motion plan')
    keys=set()
    for r in data:
        key=tuple(r[t] for t in ('site','regime','direction','arm','kind','fraction'))
        check(key not in keys)
        keys.add(key)
        check(r['fields']==108 and r['first_seed']==150260000+108*(r['kind']!='positive'))
        x,y=SITES[r['site']]
        check((x,y)==(r['x'],r['y']))
        u,v=r['E_x'],r['E_y']
        check(abs(u)+.4<16 and abs(v)+.4<13)
        d=math.hypot(u-x,v-y)
        check(math.isclose(d,r['shift'],abs_tol=1e-8))
        angle=math.degrees(math.atan2(v-y,u-x))%360
        check(abs(math.remainder(angle-45*DIRECTIONS.index(r['direction']),360))<1e-6)
        f=r['fraction']
        check(r['nominal_gap'] is None if f is None else
              math.isclose(r['nominal_gap'],(1-f)*d,abs_tol=1e-8))
        check(r['shift']==(4 if r['arm']=='primary' else 2))
    expected={('primary',k,f) for k in FAMILIES for f in (0,.25,.375,.5,.625,.75,1)}
    expected.update(('primary',k,None) for k in ('positive','independent','persistent'))
    expected.update(('offset','jitter',f) for f in (0,.25,.5))
    check(keys=={(s,g,d,*e) for s in SITES for g in REGIMES for d in DIRECTIONS for e in expected})
    check(len(data)==3936 and sum(r['fields'] for r in data)==425088)


if __name__=='__main__':
    path=Path(sys.argv[1])
    data=list(rows())
    verify(data)
    with path.open('x',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    print(len(data),'blocks',hashlib.sha256(path.read_bytes()).hexdigest())

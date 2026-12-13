"""Post hoc replay of the existing transient_C fields at 91% injected FWHM."""
import joint_v21 as j
import numpy as np
import csv,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor


def challenge(i):
    info,frame,_=j.scene(i)
    R=j.v1.rot(-info['theta'])
    w=np.array([info['major'],info['minor']])*.91
    T=np.linalg.cholesky(R.T@np.diag(4*(2**(1/3)-1)/w**2)@R).T
    pair=j.freeze(frame(0),frame(1),info['angle'],info['noise'],[T[0,0],T[1,1],T[0,1]])
    return dict(id=i,**j.score(info,pair,frame(2),frame(3)))


if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(challenge,range(j.GROUPS.index('transient_C'),j.N,len(j.GROUPS))))
    with (Path(sys.argv[1])/'narrow.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for key in ('proposal','C','CD'):
        print(key,[r['id'] for r in rows if r[key]])

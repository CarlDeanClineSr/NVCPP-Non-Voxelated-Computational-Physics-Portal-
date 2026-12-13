"""Summarize optical error per field, including orientation modulo 180 degrees."""
from joint_v23 import *


def errors(folder):
    records=[]
    for i in range(N):
        t,_=scene(i)
        data=json.loads((folder/f'{i:04}.abc').read_bytes())
        for mode,x in data.items():
            for method,count in [('global',5),('local',2)]:
                w,e,theta,b=old.optics(np.median(x['stars'][:count],axis=0))
                records.append(dict(id=i,mode=mode,method=method,
                    width_pct=100*(w/np.sqrt(t['major']*t['minor'])-1),
                    ellipticity=e-(1-t['minor']/t['major']),
                    angle=(theta-t['theta']+90)%180-90,beta=b-t['beta']))
    with (folder/'optics.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]))
        wr.writeheader()
        wr.writerows(records)
    print('\n## Median absolute calibration errors\n')
    print('| Mode | Stars | Width % | Ellipticity | Orientation ° | β |')
    print('|---|---|---:|---:|---:|---:|')
    for mode in ('matched','regional'):
        for method in ('global','local'):
            sub=[r for r in records if r['mode']==mode and r['method']==method]
            values=[np.median([abs(r[k]) for r in sub]) for k in ('width_pct','ellipticity','angle','beta')]
            print('|',mode,'|',method,'|',' | '.join(f'{v:.3f}' for v in values),'|')
    print('\nOrientation is poorly constrained for nearly circular stars.')


if __name__=='__main__':
    errors(Path(sys.argv[1]))

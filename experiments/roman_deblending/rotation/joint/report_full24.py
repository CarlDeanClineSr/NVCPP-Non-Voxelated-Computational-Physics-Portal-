"""Reduce the 448 method, regime and direction cells to tables with paired differences."""
import csv,sys
from pathlib import Path
from statistics import mean
from full_v24 import GROUPS,cal,det


def report(folder):
    with (folder/'directions.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==448
    lines=['# Joint fitting V2.4 • 1,200 fresh development fields','',
           '[Design, criteria and replay instructions](FULL_V24.md)','',
           'Counts are means across eight directions on the same fields. Each displacement row has 216 positive scenes. Each control column uses 108 controls. Stress uses 120 extra positives. Width is the mean of directional median absolute percentage errors over 1,200 fields.','']
    def table(names,values):
        lines.extend(['| '+' | '.join(names)+' |','|---'+'|---:'*(len(names)-1)+'|'])
        for row in values:
            lines.append('| '+' | '.join(str(v) if not isinstance(v,float) else f'{v:.3f}' for v in row)+' |')
        lines.append('')
    passing=[]
    for mode in ('matched','regional'):
        lines.extend(['## '+mode.capitalize()+' optics',''])
        def cell(m,d):
            sub=[r for r in rows if r['mode']==mode and r['method']==m and float(r['distance'])==d]
            assert len(sub)==8
            return {k:mean(float(r[k]) for r in sub) for k in sub[0] if k not in ('mode','method','direction')}
        ref=cell('local',0)
        def count(r,k):
            return r['sky_'+k]+r['mixed_'+k]
        def controls(r,k):
            return [r[g+'_'+k] for g in GROUPS[2:]]
        table(['Reference','Hits','%','Stress',*GROUPS[2:]],[[k,count(ref,k),count(ref,k)/2.16,ref['stress_'+k],*controls(ref,k)] for k in ('v2','v22','v23')])
        paired=[]
        control=[]
        for m in cal.METHODS:
            for d in det.DISTANCES:
                r=cell(m,d)
                hit=count(r,'v24')
                gates=[hit>=172.8,hit>=count(ref,'v23')-6.48,r['independent_v24']<=ref['independent_v22'],
                       r['persistent_v24']==0,r['aligned_v24']<ref['aligned_v23'],r['width']<.01]
                failures=[name for name,ok in zip(('recovery','loss','independent','persistent','aligned','width'),gates) if not ok]
                if not failures:
                    passing.append((mode,m,d))
                paired.append([m,d,hit,hit/2.16,*[count(r,k+'_'+version) for version in ('v22','v23') for k in ('gain','loss')],
                               r['stress_v24'],100*r['width'],', '.join(failures) or 'clear'])
                control.append([m,d,*controls(r,'v24')])
        table(['Method','px','Hits','%','+22','−22','+23','−23','Stress','Width %','Missed performance criteria'],paired)
        table(['Method','px',*GROUPS[2:]],control)
    lines.extend(['## Decision checks','',f'{len(passing)} of 56 method and optics combinations cleared all six performance criteria. '
                  'Gains and losses are paired against V2.2 and V2.3. Exact mimic is excluded from acceptance. Check engineering integrity separately.',''])
    (folder/'tables.md').write_text('\n'.join(lines))


if __name__=='__main__':
    report(Path(sys.argv[1]))

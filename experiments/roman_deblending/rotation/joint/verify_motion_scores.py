"""Audit all 12 disposable motion pilot fields without refitting their sources.

Image regeneration uses the simulator. Weighted gains and rule decisions are
reconstructed from the sealed ABC parameters and the observed D/E cutouts.
Simulation truth is used only for checks of the generated data and error labels.
"""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joint_v25 as j
import motion_runner as runner
import numpy as np
import plan_motion as plan
from swap_close import swap_fixed

Y, X = np.mgrid[-13:14, -13:14]
RULES = ('base','L','S','T','LS','LT','ST','LST')
EXTRA = ('local','swapped','track')


def close(a,b,tol=1.e-10):
    if not np.allclose(a,b,atol=tol,rtol=1.e-11):
        raise ValueError('numerical mismatch',a,b)


def optical(record, stars, point):
    """Construct the four nonzero cell weights directly from grid coordinates."""
    x,y=point
    assert abs(x)<=16 and abs(y)<=13
    u,v=abs(x)/16,(y+13)/26
    w=np.zeros((2,3))
    w[:,1]=np.array([1-v,v])*(1-u)
    w[:,0 if x<0 else 2]=np.array([1-v,v])*u
    w=w.ravel()
    close(w,record['weights'])
    close(w@j.cal.SITES,point)
    q=w@np.array([s['q'] for s in stars])
    close(q,record['q'])
    close(j.cal.optics(q),record['optics'])
    close(w**2@np.array([np.ravel(s['cov']) for s in stars]),np.ravel(record['cov']))
    assert np.isfinite(record['sd']).all()
    return q


def spot(center, peak, shape):
    dx,dy=X-center[0],Y-center[1]
    a,b,h,beta=shape
    return peak/(1+(a*dx+h*dy)**2+(b*dy)**2)**beta


def predict(fit, model, delta, q, sign, track=False):
    """D rolls +90, E rolls -90. Only a sky component translates with the primary."""
    z=np.array(fit['fits'][model]['p'])
    old=(*z[1:4],fit['beta'])
    scale=(q[3]-1)*q[0]*q[1]/((old[3]-1)*old[0]*old[1])
    start=z[5:7]-np.rint(delta)
    image=z[0]+spot(start+delta,z[4]*scale,q)
    target=None
    if model in ('mixed','fixed'):
        image+=spot(start+z[7:9],z[9],old)
    if model in ('mixed','sky'):
        rotated=start+sign*np.array([-z[8],z[7]])
        target=rotated+delta
        image+=spot(rotated,z[-1],old) if track else spot(target,z[-1]*scale,q)
    return image,target


def scores(fit, swapped, noise, obs, delta, q, tag):
    """No truth, labels, injected positions, fluxes or expected decision inputs."""
    if not fit['proposed']:
        return {}
    sign=1 if tag=='D' else -1
    win=fit['template']
    pred,xy=predict(fit,win,delta,q,sign)
    def improvement(null):
        return ((pred-null)*(2*obs-pred-null) /
                (100+noise**2+np.maximum(null-1000,0)))
    vs_one=improvement(predict(fit,'single',delta,q,sign)[0])
    vs_fixed=improvement(predict(fit,'fixed',delta,q,sign)[0])
    out={tag+'_single':vs_one.sum(),tag+'_fixed':vs_fixed.sum()}
    if tag=='E':
        out.update(local=vs_one[(X-xy[0])**2+(Y-xy[1])**2<=2.25].sum(),
                   swapped=improvement(predict(swapped,'fixed',delta,q,sign)[0]).sum(),
                   track=improvement(predict(fit,win,delta,q,sign,True)[0]).sum())
    return out


def key(row):
    return (row['arm'],row['kind'],int(row['shift']),row['direction'],
            float(row['fraction']) if row['fraction'] not in (None,'') else None)


def block(job):
    folder,(i,regime,site),rows=job
    counts=Counter()
    here=np.array(plan.SITES[site],dtype=float)
    path=folder/f'{i:03}_{regime}_{site}.fit'
    sha=rows[0]['sha']
    record=j.p.read(path,sha)
    meta,truth,frame=runner.scene(i,regime,site)
    n=meta['noise']
    assert meta['seed']==150269000+i
    stars=j.p.read(folder/f'{i:03}_{regime}.cal',record['cal_sha'])
    assert len(stars)==6
    for star,loc in zip(stars,j.cal.SITES):
        close(star['site'],loc)
        close(star['truth'],truth(loc))
    if site=='center':
        regenerated=j.cal.stars(meta['seed'],n,truth)
        for observed,expected in zip(stars,regenerated):
            for name in ('observed','q','cov'):
                close(observed[name],expected[name])
            counts['calibration_stars']+=1
    q0=optical(record['center'],stars,here)
    positions={}
    for dist in (2,4):
        for k,dr in enumerate(plan.DIRECTIONS):
            a=math.radians(k*45)
            shift=dist*np.array([math.cos(a),math.sin(a)])
            delta=j.det.shift(dist,dr)
            close(delta,shift)
            q=optical(record['grid'][f'{dist}_{dr}'],stars,here+delta)
            positions[dist,dr]=delta,q
    counts['calibration_sites']+=1+len(positions)
    states={}
    for kind,case in record['cases'].items():
        frames=np.stack([frame(kind,k)[0] for k in range(3)])
        assert j.p.digest(frames.tobytes())==case['pixels']
        assert j.p.digest(frames[:2].tobytes())==case['start']
        assert case['start'] in record['starts']
        fit=case['fit']
        sky=j.v.v2.decide(fit,meta['angle'])['sky']
        assert fit['proposed']==(sky['status']=='yes') and fit['template']==sky['model']
        for entry in fit['fits'].values():
            close(entry['p'][1:4],q0[:3])
        close(fit['beta'],q0[3])
        z=np.array(fit['fits'][fit['template']]['p'])
        error=np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset'])
        d_obs=frame(kind,3)[0]
        swapped=swap_fixed(fit)
        d=scores(fit,swapped,n,d_obs,j.p.ZERO,q0,'D')
        states[kind]=fit,swapped,d,j.p.digest(d_obs.tobytes()),error
        counts['cases']+=1
    for row in rows:
        arm,kind,dist,dr,frac=key(row)
        fit,swapped,d,dhash,error=states[kind]
        assert sha==row['sha'] and int(row['seed'])==meta['seed']
        assert row['D_hash']==dhash
        close(float(row['error']),error)
        assert int(row['proposed'])==fit['proposed']
        delta,q=positions[dist,dr]
        obs,aux=frame(kind,4,delta,frac or 0.)
        close([float(row['dx']),float(row['dy'])],delta)
        close([float(row['E_x']),float(row['E_y'])],here+delta,1.e-9)
        if kind in plan.FAMILIES:
            alpha=-.75 if kind=='partial_roll' else -1.
            theta=math.pi/2*alpha
            rot=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
            angle=np.random.default_rng([meta['seed'],304]).uniform(0,2*math.pi)
            loc=meta['center']+rot@meta['offset']+frac*delta+.3*np.array([math.cos(angle),math.sin(angle)])
            close([float(row['source_x']),float(row['source_y'])],loc)
            close(float(row['nominal_gap']),dist*(1-frac))
            sky=meta['center']+[meta['offset'][1],-meta['offset'][0]]+delta
            gap=np.linalg.norm(loc-sky)
            close(float(row['injected_gap']),gap)
            close(float(row['normalized_gap']),gap/j.cal.optics(q)[0])
            close(float(row['source_flux']),meta['flux']/meta['ratio']*
                  {'faint_wide':.5,'bright_narrow':1.5}.get(kind,1.))
            counts['motion_views']+=1
        assert j.p.digest(obs.tobytes())==row['E_hash']
        e=scores(fit,swapped,n,obs,delta,q,'E')
        if fit['proposed']:
            computed={**d,**e}
            close([float(row[k]) for k in computed],list(computed.values()),1.e-8)
            counts['proposed_views']+=1
        else:
            for name in ('D_single','D_fixed','E_single','E_fixed',*EXTRA):
                assert not row[name] or math.isnan(float(row[name]))
        pass_d=bool(d) and min(d.values())>10
        assert int(row['D_pass'])==pass_d
        base=pass_d and min(e['E_single'],e['E_fixed'])>10
        for rule in RULES:
            keep=base and ('L' not in rule or e['local']>0) and (
                'S' not in rule or e['swapped']>10) and ('T' not in rule or e['track']>10)
            assert int(row[rule])==keep,(i,site,regime,key(row),rule)
        counts['views']+=1
        counts['decisions']+=len(RULES)
    assert j.p.digest(path.read_bytes())==sha
    return counts


def verify(folder):
    if not __debug__:
        raise ValueError('enable assertions')
    grouped=defaultdict(list)
    schedule=defaultdict(set)
    for row in plan.rows():
        schedule[row['regime'],row['site']].add(key(row))
    with (folder/'views.csv').open(newline='') as stream:
        for r in csv.DictReader(stream):
            grouped[int(r['id']),r['regime'],r['site']].append(r)
    assert set(grouped)=={(i,r,s) for i in range(12) for r,s in schedule}
    for (_,regime,site),rows in grouped.items():
        assert len(rows)==328 and {key(row) for row in rows}==schedule[regime,site]
    with ProcessPoolExecutor(6) as pool:
        total=sum(pool.map(block,[(folder,k,v) for k,v in grouped.items()]),Counter())
    assert total['views']==47232 and total['decisions']==377856
    assert total['calibration_stars']==216
    print(json.dumps(dict(total),sort_keys=True))


if __name__=='__main__':
    verify(Path(sys.argv[1]))

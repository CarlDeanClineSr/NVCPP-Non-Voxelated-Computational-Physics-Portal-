"""Fixed-only label stabilization. The preparation API has no D/E or truth input."""
from copy import deepcopy
import motion_runner as r
from motion_runner import j,v,p,np,require
from scipy.ndimage import gaussian_filter
from swap_close import swap_fixed

TOLERANCE=1.0

def centroid(abc):
    """Smoothed core location followed by a positive local first moment."""
    cube=np.asarray(abc,float)
    require(cube.shape==(3,27,27) and np.isfinite(cube).all(),'invalid A-C pixels')
    im=cube.mean(axis=0)
    y,x=np.mgrid[-13:14,-13:14]
    z=im-np.median(im)
    smooth=gaussian_filter(z,1.)
    # The acquisition center is the stamp center, not the injected position.
    k=np.argmax(np.where(x*x+y*y<=16,smooth,-np.inf))
    sq=(x-x.flat[k])**2+(y-y.flat[k])**2
    w=np.where(sq<=6.25,np.maximum(z,0),0)
    if w.sum()<=0:
        return None
    return np.array([(w*x).sum(),(w*y).sum()])/w.sum()

def order(fit):
    z=np.array(fit['fits']['fixed']['p'])
    require(z.shape==(10,) and np.isfinite(z).all(),'invalid fixed fit')
    x,y=z[5:7]
    dx,dy=z[7:9]
    if (-z[9],x+dx,y+dy)<(-z[4],x,y):
        return swap_fixed(fit)
    return deepcopy(fit)

def prepare(fit,anchor,angle):
    canon=order(fit)
    z=np.array(canon['fits']['fixed']['p'])
    distances=[None,None]
    status='unmeasured'
    if anchor is not None:
        distances=[float(np.linalg.norm(x-anchor)) for x in (z[5:7],z[5:7]+z[7:9])]
        near,other=[d<=TOLERANCE for d in distances]
        if z[4]==z[9]:
            status='equal_peaks'
        elif near and other:
            status='both_near'
        elif near:
            status='anchored'
        elif other:
            status='fainter_near'
        else:
            status='neither_near'
    decision=v.v2.decide(canon,angle)
    canon['template']=decision['sky']['model']
    canon['proposed']=decision['sky']['status']=='yes'
    require(canon['proposed']==fit['proposed'],'proposal changed under canonicalization')
    return dict(canonical=canon,opposite=swap_fixed(canon),anchor_status=status,
                distances=distances,proposal=decision)

def gains(fit,D,E,delta,q,n):
    d=v.old.assess(fit,D,90,n)
    out=j.confirm(fit,d,E,delta,q,n)
    if fit['proposed']:
        require(set(d)=={'fixed','single'} and np.isfinite([*d.values(),*[
            out[k] for k in ('E_single','E_fixed','swapped','local','track')]]).all(),
            'nonfinite proposed gain')
    return dict(out,D_single=d.get('single'),D_fixed=d.get('fixed'))

def resolve(a,b,anchored,proposed):
    empty={k:0 for k in j.RULES}
    if not proposed:
        return dict(stable=empty,centroid=empty,ambiguous=0,assignment_split=0,
                    outcome='no_proposal',fallback='none',minimum=None)
    require(np.allclose([a['local'],a['track'],a['E_single'],a['swapped'],a['E_fixed'],a['D_fixed']],
                        [b['local'],b['track'],b['E_single'],b['E_fixed'],b['swapped'],b['D_fixed']],
                        rtol=1.e-10,atol=1.e-8),'assignment scores inconsistent')
    challenged={f'{t}_{name}':s[t+'_fixed'] for name,s in [('bright',a),('faint',b)] for t in ('D','E')}
    challenged.update(D_single=a['D_single'],E_single=a['E_single'])
    strongest=min(challenged,key=challenged.get)
    minimum=challenged[strongest]
    split=(a['E_fixed']>10)!=(b['E_fixed']>10)
    ambiguous=a['base']!=b['base']
    stable={k:int(anchored and a[k] and b[k]) for k in j.RULES}
    require(stable['base']==int(anchored and minimum>10),'gate mismatch')
    if not anchored:
        outcome='centroid_abstain'
    elif ambiguous:
        outcome='assignment_abstain'
    elif minimum<=10:
        outcome='gain_reject'
    else:
        outcome='base_confirmed'
    return dict(stable=stable,centroid={k:int(anchored and a[k]) for k in j.RULES},
                ambiguous=int(ambiguous),assignment_split=int(split),outcome=outcome,
                fallback=strongest if minimum<=10 else 'none',minimum=minimum)

def evaluate(record,D,E,delta,q,n):
    bright=gains(record['canonical'],D,E,delta,q,n)
    faint=gains(record['opposite'],D,E,delta,q,n)
    out=resolve(bright,faint,record['anchor_status']=='anchored',record['canonical']['proposed'])
    return out,bright,faint

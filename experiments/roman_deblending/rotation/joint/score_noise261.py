"""Confirm sealed, repeated fits. Alternative templates are diagnostic only."""
from noise261 import *
from identity_v261 import prepare,evaluate,centroid,gains,swap_fixed
from motion_runner import j
import csv,copy

def table(path,rows):
    with path.open('x',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def label(status,fit,decision,b,f,error,i):
    if not fit['proposed']:return status
    if decision['outcome']=='centroid_abstain':return 'centroid'
    for k,z in [('D_single',b['D_single']),('D_fixed',b['D_fixed']),('E_single',b['E_single']),
                ('E_bright',b['E_fixed']),('E_faint',f['E_fixed']),('track',b['track'])]:
        if z<=10:return k
    if i==18 and error>1:return 'location'
    return 'call'

def one(root,bank,key,token):
    i,k,draw,limit=map(int,key.split('.')[0].split('_'))
    data,frame,read=inputs(root,i)
    meta=data['meta']
    n,a=meta['noise'],meta['angle']
    if draw<0:
        rec=read('120.fit')
        seed=meta['seed']
        abc=np.array(data['abc'])
    else:
        rec=p.read(bank/key,token)
        seed=rec['seed']
        abc=np.array(rec['abc'])
        require(seed==150282000+100*i+draw and rec['scene']==KINDS[i][k] and
                rec['calibration']==p.digest(p.pack(data['stars'])),'wrong field')
    kind=KINDS[i][k]
    require(np.array_equal(abc,[render(frame,i,kind,seed,t)[0] for t in range(3)]),'ABC mismatch')
    D=render(frame,i,kind,seed,3)[0]
    arm=rec['arms']['C']
    fit=arm['fit']
    anchor=centroid(abc)
    frozen=prepare(fit,anchor,a)
    flip=prepare(swap_fixed(fit),anchor,a)
    seal=p.pack(frozen)
    status=arm['decision']['sky']['status']
    template=fit['template']
    z=np.array(fit['fits'][template]['p'])
    error=np.linalg.norm(z[5:7]+z[7:9]-meta['center']-meta['offset'])
    retained=list(rec['start']['fits'].values())+search.retained(rec)
    fx=fit['fits']['fixed']['p']
    base=dict(field=i,scene=kind,draw=draw,seed=seed,limit=limit,status=status,template=template)
    row=dict(base,retained=len(retained),failures=sum(not x['ok'] for x in retained),
             exhausted=sum(x.get('steps',x.get('calls'))>=limit for x in retained),
             failed_trials=sum(not m['ok'] for group in rec['bank'] for t in group for m in t.values()),
             winner=arm['decision']['winner'],reason=arm['decision']['reason'],
             centroid_offset=np.linalg.norm(anchor-meta['center']),bright_distance=frozen['distances'][0],
             anchor_status=frozen['anchor_status'],reversed=int(fx[9]>fx[4]),error=error,
             sky_minus_mixed=fit['fits']['sky']['bic']-fit['fits']['mixed']['bic'])
    for m,obj in fit['fits'].items():
        row[m+'_bic']=obj['bic']
        pred=np.stack([v.old.predict(fit,t,m) for t in (0,a,-30)])
        row[m+'_abc_rms']=np.sqrt(np.mean((abc-pred)**2))
        row[m+'_d_rms']=np.sqrt(np.mean((D-v.old.predict(fit,90,m))**2))
    alt=copy.deepcopy(frozen)
    for tag in ('canonical','opposite'):
        alt[tag]['template']='mixed' if template=='sky' else 'sky'
    alt_z=np.array(fit['fits'][alt['canonical']['template']]['p'])
    alt_error=np.linalg.norm(alt_z[5:7]+alt_z[7:9]-meta['center']-meta['offset'])
    u=np.array(frozen['canonical']['fits']['fixed']['p'])
    views=[]
    for name,(E,aux) in pixels(frame,i,kind,seed):
        dr,f=name.split('_')
        delta=det.shift(4,dr)
        q=np.array(data['grid'][dr]['q'])
        args=D,E,delta,q,n
        result,b,s=evaluate(frozen,*args)
        other=evaluate(flip,*args)[0]
        require(result['stable']==other['stable'],'invariance failure')
        original=gains(fit,*args)
        require(result['stable']['T']==int(original['ST'] and frozen['anchor_status']=='anchored'),'ST mismatch')
        ablation=evaluate(alt,*args)[0]
        stop=label(status,fit,result,b,s,error,i)
        fixed=np.array(meta['center'])+meta['offset']
        gap=np.linalg.norm(aux['loc']-aux['sky']) if i==16 else np.linalg.norm(aux['sky']-fixed)
        fixed_distance=np.linalg.norm(u[5:7]+u[7:9]-aux['loc'])
        sky_distance=np.linalg.norm(z[5:7]+v.rot(-90)@z[7:9]+delta-aux['loc'])
        def rms(m):
            pred=p.prediction(frozen['canonical'],m,delta,-90,q)
            return np.sqrt(np.mean((E-pred)**2))
        item=dict(base,direction=dr,fraction=float(f),gap=gap,E_hash=p.digest(E.tobytes()),
            stop=stop,assignment_abstain=result['ambiguous'],old_T=original['T'],
            alt_error=alt_error,fixed_distance=fixed_distance,sky_distance=sky_distance,
            alt_T=ablation['stable']['T'],D_single=b['D_single'],D_fixed=b['D_fixed'],
            E_single=b['E_single'],E_bright=b['E_fixed'],E_faint=s['E_fixed'],track=b['track'],
            local=b['local'],fixed_rms=rms('fixed'),sky_rms=rms('sky'),mixed_rms=rms('mixed'),
            **result['stable'])
        require((stop=='call')==bool(item['T'] and (i==16 or error<=1)),'decision mismatch')
        views.append(item)
    require(p.pack(frozen)==seal,'fit changed')
    return row,views

def run(root,bank,out):
    out.mkdir()
    hashes={name:h for h,name in (s.split() for s in (bank/'SHA256SUMS').read_text().splitlines())}
    jobs=[(root,bank,f'{i}_0_-1_120.fit',None) for i in KINDS]
    jobs.extend((root,bank,name,h) for name,h in sorted(hashes.items()))
    trials=[];views=[]
    with ProcessPoolExecutor(5) as pool:
        for a,b in pool.map(unpack,jobs):
            trials.append(a)
            views.extend(b)
    for i in KINDS:
        for k in (0,1):
            names=[x for x in trials if x['field']==i and x['scene']==KINDS[i][k] and x['draw']>=0 and x['limit']==120]
            require(sorted(x['draw'] for x in names)==list(range(DRAWS)),'missing trial')
    require(len([x for x in views if x['draw']>=0 and x['limit']==120])==2560,'wrong counts')
    table(out/'fits.csv',trials)
    table(out/'views.csv',views)
    print(len(trials),len(views))

def unpack(args):return one(*args)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

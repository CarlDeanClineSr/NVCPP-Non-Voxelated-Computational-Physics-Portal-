"""Pair immutable V2.6 records with the label-invariant scoring layer."""
import identity_v261 as ident
from identity_v261 import v,p,r,j,np,require,swap_fixed
from motion_runner import det,Path
from schedule_v261 import check,ROOT
import csv,sys,json
from collections import Counter,defaultdict

PILOT='157bb80fd0dceffcf19bd198c052f12bc6bed2d9b8b9326f5228b55258290c08'

def field(root,cohort,stem,limit,rows,hashes,dest,counts):
    def load(suffix):
        name=stem+suffix
        return p.read(root/name,hashes[name])
    data=load('.input')
    rec=load('_'+str(limit)+'.fit')
    require(rec['input']==hashes[stem+'.input'],'wrong ABC calibration seal')
    meta=data['meta']
    abc=np.array(data['abc'])
    n,a=meta['noise'],meta['angle']
    anchor=ident.centroid(abc)
    prepared={}
    for arm in sorted({x['arm'] for x in rows}):
        fit=rec['arms'][arm]['fit']
        first=ident.prepare(fit,anchor,a)
        flip=ident.prepare(swap_fixed(fit),anchor,a)
        require(first['proposal']==flip['proposal'] and first['anchor_status']==flip['anchor_status'],
                'preparation is label dependent')
        prepared[arm]=[first,flip]
    frozen=dest/f'{cohort}_{stem}_{limit}.identity'
    token=r.seal(frozen,p.pack(dict(anchor=anchor,models=prepared,source=hashes[stem+'_'+str(limit)+'.fit'])))
    sealed=p.read(frozen,token)
    raw=load('.pixels')
    D=np.array(raw['D'])
    # Detector-fixed and primary components do not move relative to each other in A-D.
    for h,group in enumerate(rec['bank']):
        for attempt in group:
            test=dict(fits=attempt,beta=rec['nodes'][h][3])
            other=swap_fixed(test)
            # No roll dependence under the fixed hypothesis. Check all four residual arrays.
            im=v.old.predict(test,0,'fixed')
            alt=v.old.predict(other,90,'fixed')
            require(np.allclose(im,alt,atol=1e-8,rtol=1e-11),'A-D label symmetry')
            counts[cohort+'_fixed_trials']+=1
    for x in rows:
        arm=x['arm']
        fit=rec['arms'][arm]['fit']
        dr=x['direction']
        require(x['seal']==sealed['source'] and x['pixels']==hashes[stem+'.pixels'],'wrong score links')
        q=np.array(data['grid'][dr]['q'])
        E=np.array(raw[dr+'_'+x['fraction']])
        args=D,E,det.shift(4,dr),q,n
        first,flip=sealed['models'][arm]
        old=ident.gains(fit,*args)
        for k,val in old.items():
            require(x[k]==str(val) if val is not None else x[k]=='','V2.6 mismatch '+k)
        flipped=ident.gains(swap_fixed(fit),*args)
        outcome,b,c=ident.evaluate(first,*args)
        check_out,_,_=ident.evaluate(flip,*args)
        for k in ['stable','centroid','ambiguous','assignment_split','outcome']:
            require(outcome[k]==check_out[k],'exchange affected '+k)
        row={k:x[k] for k in ['id','seed','scene','kind','site','regime','limit','arm',
                               'direction','fraction','status','eligible','error']}
        z=fit['fits']['fixed']['p']
        row.update(cohort=cohort,anchor_status=first['anchor_status'],centroid_ok=int(first['anchor_status']=='anchored'),
                   bright_distance=first['distances'][0],faint_distance=first['distances'][1],
                   reversed=int(z[4]<z[9]),canonical_status=first['proposal']['sky']['status'],
                   anchor_x=None if anchor is None else anchor[0],anchor_y=None if anchor is None else anchor[1],
                   D_fixed=b['D_fixed'],D_single=b['D_single'],E_single=b['E_single'],
                   E_bright=b['E_fixed'],E_faint=c['E_fixed'],track=b['track'],local=b['local'],identity_sha=token)
        for k in ('outcome','fallback','minimum','ambiguous','assignment_split'):row[k]=outcome[k]
        for tag,result in [('old',old),('exchanged',flipped),('anchor',outcome['centroid']),
                           ('stable',outcome['stable']),('swapped_stable',check_out['stable'])]:
            for rule in j.RULES:row[tag+'_'+rule]=result[rule]
        yield row
    require(p.digest(p.pack(sealed))==token,'frozen model changed')

def run(fresh,regression,dest):
    dest.mkdir()
    schedule=check(ROOT/'pilot_v261.csv')
    rows=[]
    counts=Counter()
    for cohort,root in [('fresh',fresh),('regression',regression)]:
        manifest=r.digest_file(root/'SHA256SUMS')
        if cohort=='regression':require(manifest==PILOT,'incorrect pilot')
        hashes={name:h for h,name in (s.split() for s in (root/'SHA256SUMS').read_text().splitlines())}
        require(hashes['scores.csv']==r.digest_file(root/'scores.csv'),'scores changed')
        groups=defaultdict(list)
        with (root/'scores.csv').open() as src:
            for x in csv.DictReader(src):
                i=int(x['id'])
                if cohort=='regression':
                    if i not in (0,15):continue
                else:
                    require(i in range(24) and all(str(val)==x[k] for k,val in schedule[i].items()),'wrong schedule')
                groups[f'{i:02}',int(x['limit'])].append(x)
        for (stem,limit),block in sorted(groups.items()):
            rows.extend(field(root,cohort,stem,limit,block,hashes,dest,counts))
        chosen=[x for x in rows if x['cohort']==cohort]
        keys=lambda lim:{(x['id'],x['arm'],x['direction'],x['fraction']) for x in chosen if int(x['limit'])==lim}
        require(len(keys(120))==(1920 if cohort=='fresh' else 256) and
                len(chosen)==len(keys(120))+len(keys(480)),'missing or duplicate')
        counts[cohort+'_primary']=len(keys(120))
        counts[cohort+'_retry']=len(keys(480))
        counts[cohort+'_manifest']=manifest
    with (dest/'decisions.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (dest/'audit.json').write_text(json.dumps(counts,indent=2,sort_keys=True)+'\n')
    (dest/'SHA256SUMS').write_text(''.join(f'{r.digest_file(f)}  {f.name}\n' for f in sorted(dest.iterdir())))
    print(dict(counts))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

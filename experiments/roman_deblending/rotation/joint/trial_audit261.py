"""Shadow residuals of all fixed starts. Outputs never enter proposal or confirmation."""
from run_v261 import PILOT
from motion_runner import p,v,np,det,require,Path
from swap_close import swap_fixed
from audit_v26 import read
import motion_runner as r
import csv,gzip,sys,json

def rms(im,expected):
    return np.sqrt(np.mean((im-expected)**2,axis=(-2,-1)))

def audit(fresh,regression,result,output):
    meta=json.loads((result/'audit.json').read_bytes())
    fieldnames=['cohort','id','limit','node','start','ok','view','raw_rms','swapped_rms']
    count=0
    with output.open('xb') as raw,gzip.GzipFile(filename='',mode='wb',mtime=0,fileobj=raw) as out:
        out.write((','.join(fieldnames)+'\n').encode())
        for cohort,root,ids in [('fresh',fresh,range(24)),('regression',regression,[0,15])]:
            digest=r.digest_file(root/'SHA256SUMS')
            require(digest==meta[cohort+'_manifest'] and (cohort=='fresh' or digest==PILOT),'manifest')
            hashes={name:h for h,name in (s.split() for s in (root/'SHA256SUMS').read_text().splitlines())}
            for i in ids:
                def get(key):
                    name=f'{i:02}'+key
                    return p.read(root/name,hashes[name])
                data,rawpix=get('.input'),get('.pixels')
                ad=np.stack([*data['abc'],rawpix['D']])
                for num in (120,480):
                    if f'{i:02}_{num}.fit' not in hashes:continue
                    rec=get(f'_{num}.fit')
                    for h,group in enumerate(rec['bank']):
                        for k,fit in enumerate(group):
                            f=dict(fits=fit,beta=rec['nodes'][h][3])
                            pair=(f,swap_fixed(f))
                            both=[rms(ad,v.old.predict(obj,0,'fixed')) for obj in pair]
                            require(np.allclose(*both,rtol=1e-12,atol=1e-10),'A-D asymmetric')
                            prefix=f"{cohort},{i},{num},{h},{k},{int(fit['fixed']['ok'])},"
                            for name,x,y in zip('ABCD',*both):
                                out.write(f'{prefix}{name},{x},{y}\n'.encode())
                            cache={}
                            for name,im in rawpix.items():
                                if name=='D':continue
                                dr=name.split('_')[0]
                                if dr not in cache:
                                    q=data['grid'][dr]['q']
                                    cache[dr]=[p.prediction(obj,'fixed',det.shift(4,dr),-90,q) for obj in pair]
                                x,y=[rms(np.array(im),pred) for pred in cache[dr]]
                                require(np.isfinite([x,y]).all(),'nonfinite residual')
                                out.write(f'{prefix}E_{name},{x},{y}\n'.encode())
                                count+=1
    print(count,'paired E residuals')
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))

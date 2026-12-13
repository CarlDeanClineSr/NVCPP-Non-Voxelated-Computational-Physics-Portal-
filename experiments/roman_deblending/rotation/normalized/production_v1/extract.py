import zipfile,hashlib,json,platform
from pathlib import Path
import pandas as pd,numpy as np,scipy,sklearn
out=Path('results')
out.mkdir(exist_ok=True)
manifest=[]
for mode,n,total in [('production',324,641520),('controls',12,1200)]:
 root=Path(mode)
 for table in ['fields','decisions']:
  with (out/f'{mode}_{table}.csv').open('wb') as dest:
   for i in range(n):
    p=root/f'block-{i:03}.zip'
    receipt=json.loads(p.with_suffix('.json').read_text())
    if table=='fields':
     assert hashlib.sha256(p.read_bytes()).hexdigest()==receipt['sha256']
     manifest.append(dict(mode=mode,**receipt))
    with zipfile.ZipFile(p) as z:
     data=z.read(table+'.csv')
     dest.write(data if not i else data.split(b'\n',1)[1])
 fields=pd.read_csv(out/f'{mode}_fields.csv')
 assert fields.seed.is_unique and len(fields)==(19440 if mode=='production' else 1200)
 d=pd.read_csv(out/f'{mode}_decisions.csv',usecols=['seed','slot','truth','decision','block','fold','angle_deg'])
 assert len(d)==total and not d.duplicated(['seed','slot','truth']).any()
 assert set(d.seed)==set(fields.seed)
 if mode=='production':
  assert d.groupby('seed').size().eq(33).all() and d.groupby('seed').fold.nunique().eq(1).all()
  z=d.angle_deg==0
  assert z.sum()==58320 and d.loc[z,'decision'].eq('uncertain').all()
pd.DataFrame(manifest).to_csv(out/'receipts.csv',index=False)
(out/'versions.json').write_text(json.dumps(dict(python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__),indent=2))
print('data integrity passed')

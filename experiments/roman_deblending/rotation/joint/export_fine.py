"""Compact public records for GitHub. Keep full star pixels in the raw archive."""
import gzip
import json
import lzma
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo


def export(folder, dest):
    dest.mkdir(exist_ok=True)
    for name in ('summary.csv','intervals.csv','directions.csv','optics.csv',
                 'q_bins.csv','Q.md','transition.png','SHA256SUMS'):
        shutil.copyfile(folder/name, dest/name)
    with ZipFile(dest/'fits.zip','w') as fits, lzma.open(dest/'stars.jsonl.xz','wt') as stars:
        for i in range(252):
            for ext in ('ab','abc'):
                f=folder/f'{i:03}.{ext}'
                fits.writestr(ZipInfo(f.name), f.read_bytes())
            cal=json.loads(gzip.decompress((folder/f'{i:03}.cal').read_bytes()))
            for j, row in enumerate(cal['stars']):
                del row['observed']
                stars.write(json.dumps(dict(id=i, star=j, **row))+'\n')
    with lzma.open(dest/'decisions.csv.xz','wb') as out:
        out.write((folder/'decisions.csv').read_bytes())


if __name__=='__main__':
    export(Path(sys.argv[1]),Path(sys.argv[2]))

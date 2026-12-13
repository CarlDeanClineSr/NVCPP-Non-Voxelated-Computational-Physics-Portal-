"""Deterministic evidence archives and lossless primary table reconstruction."""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def check(root):
    totals = {}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest,name = line.split('  ')
        if name in totals or Path(name).name != name or sha(root/name)!=digest:
            raise ValueError('invalid file '+name)
        totals[name]=digest
    if set(totals)|{'SHA256SUMS'} != {p.name for p in root.iterdir()}:
        raise ValueError('file list mismatch')


def pack(path, root, files):
    path = Path(path)
    names = set()
    with ZipFile(path,'x',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(files):
            name = file.relative_to(root).as_posix()
            if name in names:
                raise ValueError('duplicate file')
            names.add(name)
            info = ZipInfo(name)
            info.compress_type = ZIP_STORED if file.suffix in ('.fit','.cal','.gz','.png') else ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            with file.open('rb') as source, z.open(info,'w') as out:
                shutil.copyfileobj(source,out,length=1<<20)
    with ZipFile(path) as z:
        if z.testzip() or set(z.namelist())!=names:
            raise ValueError('bad archive')
    print(sha(path),path,path.stat().st_size,flush=True)


def rebuild(root):
    from motion_runner import SECTIONS
    # Concatenate original rows in runner order. No rendering, fitting or scoring.
    path = root/'views.csv'
    tmp = root/'views.csv.part'
    if path.exists():
        raise FileExistsError(path)
    header = None
    with tmp.open('xb') as out:
        for regime,site in SECTIONS:
            for i in range(216):
                with gzip.open(root/f'{i:03}_{regime}_{site}.csv.gz','rb') as src:
                    h = src.readline()
                    if header is None:
                        header = h
                        out.write(header)
                    if h != header:
                        raise ValueError('wrong header')
                    shutil.copyfileobj(src,out)
    if f'{sha(tmp)}  views.csv' not in (root/'SHA256SUMS').read_text().splitlines():
        raise ValueError('assembled checksum mismatch')
    tmp.rename(path)
    check(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['primary','secondary','rebuild','check'])
    parser.add_argument('root',type=Path)
    opts = parser.parse_args()
    root = opts.root
    if opts.mode=='rebuild':
        rebuild(root)
    else:
        check(root)
        if opts.mode=='primary':
            files = set(root.iterdir())-{root/'views.csv'}
            scores = {f for f in files if f.name.endswith('.csv.gz')}
            if len(scores)!=2592 or len(files)!=8427:
                raise ValueError('wrong primary inventory')
            pack('NVCPP-V25-Full-Fits.zip',root,files-scores)
            pack('NVCPP-V25-Full-Scores.zip',root,scores)
        elif opts.mode=='secondary':
            pack('NVCPP-V25-Full-Replay.zip',root,root.iterdir())

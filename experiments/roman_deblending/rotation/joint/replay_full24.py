"""Fresh computation of a deterministic stratified sample covering all groups."""
from score_full24 import *
import tempfile


def replay(args):
    source,folder,i=args
    fit((folder,i))
    save((folder,i))
    for ext in ('ab','fit','sha','log'):
        name=f'{i:04}.{ext}'
        if (source/name).read_bytes()!=(folder/name).read_bytes():
            raise ValueError(name)
    return i


if __name__=='__main__':
    ids=[*range(10),*range(1070,1080),1080,1119,1159,1199]
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(4) as pool:
        print('identical',list(pool.map(replay,((Path(sys.argv[1]),Path(tmp),i) for i in ids))))

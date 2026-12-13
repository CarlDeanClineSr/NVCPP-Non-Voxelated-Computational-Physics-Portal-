"""Replay every development field in a temporary directory, verifying byte identity."""
from replay_full24 import *


def recheck(source):
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(6) as pool:
        folder=Path(tmp)
        for start in range(0,N,100):
            ids=range(start,start+100)
            completed=list(pool.map(replay,((source,folder,i) for i in ids)))
            assert completed==list(ids)
            print('byte-identical through',completed[-1],flush=True)


if __name__=='__main__':
    recheck(Path(sys.argv[1]))

"""Generate immutable V2.6 comparison records under the V2.6.1 seed block."""
from pathlib import Path
from unittest.mock import patch
import sys
import pilot_v26
from schedule_v261 import check,ROOT

def generate(folder,workers):
    data=check(ROOT/'pilot_v261.csv')
    with patch.object(pilot_v26,'check',return_value=data):
        pilot_v26.run(folder,workers)

if __name__=='__main__':
    generate(Path(sys.argv[1]),int(sys.argv[2]))

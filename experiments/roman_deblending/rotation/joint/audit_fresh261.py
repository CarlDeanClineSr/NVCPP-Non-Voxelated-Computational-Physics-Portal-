"""Use V2.6 numerical checks with the pinned V2.6.1 development seeds."""
from unittest.mock import patch
import audit_v26
from schedule_v261 import check,ROOT
from pathlib import Path
import sys

if __name__=='__main__':
    with patch.object(audit_v26,'check',return_value=check(ROOT/'pilot_v261.csv')):
        audit_v26.audit(Path(sys.argv[1]))

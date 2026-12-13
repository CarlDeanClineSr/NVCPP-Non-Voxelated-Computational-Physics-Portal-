import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import schedule_v26 as s
from verify_v26 import check
from proposal_v26 import optics,np

class PilotTests(unittest.TestCase):
    def test_generation(self):
        with tempfile.TemporaryDirectory() as d:
            for mode,fn,n in [(False,s.pilot,24),(True,s.full,3936)]:
                file=Path(d)/str(mode)
                s.write(file,fn())
                self.assertEqual(len(check(file,mode)),n)
                with self.assertRaises(FileExistsError):s.write(file,fn())
                raw=file.read_bytes()
                for bad in [raw[:-3],raw+raw,raw.replace(b'center',b'corner'),raw.replace(b'15027',b'15026')]:
                    file.write_bytes(bad)
                    with self.assertRaises(ValueError):check(file,mode)

    def test_covariance(self):
        q=np.array([.3,.4,.02,2.8])
        B=np.eye(4)*.01
        B[0,1]=.004
        nodes,w=optics(dict(q=q,cov=B@B.T))
        np.testing.assert_allclose(w@nodes,q)
        np.testing.assert_allclose(np.cov(nodes.T,aweights=w,ddof=0),B@B.T,atol=1e-12)
        for bad in [-B@B.T,np.eye(4)]:
            with self.assertRaises(ValueError):optics(dict(q=q,cov=bad))

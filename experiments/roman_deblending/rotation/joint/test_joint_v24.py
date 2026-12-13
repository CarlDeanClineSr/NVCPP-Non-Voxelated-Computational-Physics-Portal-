import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint_v24 as j
import numpy as np


class PilotTests(unittest.TestCase):
    def test_geometry(self):
        for d in j.det.DISTANCES:
            for direction in j.det.DIRECTIONS:
                shift=j.det.shift(d,direction)
                p,s,f,q=j.det.positions([1,1],[2,0],shift,-90,2.)
                np.testing.assert_allclose(p,[1,1]+shift,atol=1e-12)
                np.testing.assert_allclose(s,[1,-1]+shift,atol=1e-12)
                np.testing.assert_allclose(f,[3,1])
                self.assertAlmostEqual(q,d/2)
                self.assertEqual(j.det.crop(np.zeros((65,65)),shift).shape,(27,27))

    def test_interpolation(self):
        for xy in ([0,0],[-8,3],[1.3,-4.7],[16,13]):
            w=j.cal.weights('bilinear',xy)
            np.testing.assert_allclose(w@j.cal.SITES,xy,atol=1e-12)
            for method in j.cal.METHODS:
                self.assertAlmostEqual(sum(j.cal.weights(method,xy)),1)
        records=[dict(q=[.32,.3,.05,3.],cov=np.eye(4))]*6
        est=j.cal.estimate(records,'global',[0,0])
        np.testing.assert_allclose(est['cov'],np.eye(4)/6)

    def test_freeze(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test'
            h=j.freeze_parameters(p,{'x':123})
            self.assertEqual(j.read(p,h)['x'],123)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                j.read(p,h)

    def test_veto(self):
        ok=dict(single=11,fixed=12)
        self.assertTrue(j.evaluate_decision(ok,ok))
        for bad in ({},dict(single=10,fixed=12),dict(single=20,fixed=0)):
            self.assertFalse(j.evaluate_decision(ok,bad))
            self.assertFalse(j.evaluate_decision(bad,ok))

    def test_fixed_and_sky(self):
        p=[1000,.32,.32,0,500,0,0,4,0,200]
        f=dict(beta=3,fits={m:dict(p=p) for m in ('sky','fixed','single')})
        pred=lambda m:j.prediction(f,m,np.array([2.,0]),-90,[.32,.32,0,3])
        for m,expected in [('sky',(9,13)),('fixed',(13,15))]:
            im=pred(m)-pred('single')
            self.assertEqual(np.unravel_index(im.argmax(),im.shape),expected)
        with self.assertRaises(ValueError):
            j.scene(36,True)

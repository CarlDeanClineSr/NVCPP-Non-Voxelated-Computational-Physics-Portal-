"""Boundary, motion, and component assignment tests for the E safeguards."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint_v25 as j
import swap_close as alt
import numpy as np


class Safeguards(unittest.TestCase):
    def test_thresholds(self):
        self.assertFalse(any(j.decisions(False,1,11,11).values()))
        for bit in range(3):
            for bad in (0, np.nan, np.inf, -1, (0,10,10)[bit]):
                values=[.001,10.001,10.001]
                values[bit]=bad
                for name,ok in j.decisions(True,*values).items():
                    self.assertEqual(ok,int('LST'[bit] not in name))
        self.assertTrue(all(j.decisions(True,.001,10.001,10.001).values()))

    def test_exposure_isolation(self):
        info,_,frame=j.scene(108,'aligned')
        self.assertEqual(info['seed'],150250108)
        with self.assertRaises(ValueError):
            frame(3,j.p.ZERO,.25)
        s=j.det.shift(4,'NW')
        self.assertEqual(len({frame(4,s,a).tobytes() for a in (0,.25,.5,.75,1)}),5)
        with self.assertRaises(ValueError):
            j.scene(252,'aligned')

    def test_exact_templates(self):
        q=np.array([.32,.33,.01,3.])
        z=[1000,*q[:3],300,0.,0.,5.,0.,100.]
        fit=dict(template='sky',beta=3.,proposed=True,
                 fits={'sky':dict(p=z),'single':dict(p=z[:7]),'fixed':dict(p=z.copy())})
        s=j.det.shift(4,'N')
        sky=j.p.prediction(fit,'sky',s,-90,q)
        ghost=alt.track_null(fit,s,q)
        swapped=alt.swap_fixed(fit)
        fixed=j.p.prediction(swapped,'fixed',s,-90,q)
        d=dict(single=20,fixed=20)
        self.assertTrue(j.confirm(fit,d,sky,s,q,6)['LST'])
        self.assertLess(j.confirm(fit,d,ghost,s,q,6)['track'],0)
        self.assertLess(j.confirm(fit,d,fixed,s,q,6)['swapped'],0)
        self.assertLess(j.confirm(fit,d,j.p.prediction(fit,'single',s,-90,q),s,q,6)['local'],0)
        self.assertEqual(z[4],300)

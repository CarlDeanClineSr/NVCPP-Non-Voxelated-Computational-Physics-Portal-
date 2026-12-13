import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint_v21 as j
import numpy as np
import unittest


class TestV21(unittest.TestCase):
    def test_fresh(self):
        self.assertEqual(j.N,1080)
        seeds = {j.scene(i)[0]['seed'] for i in range(j.N)}
        self.assertEqual(seeds,set(range(92100000,92101080)))
        with self.assertRaises(ValueError):
            j.scene(j.N)

    def test_calibration(self):
        p=np.array([1000,.32,.29,.01,2300,.1,.2])
        star=j.v1.ref.model(p)
        shape,_=j.calibrate([star]*5,6)
        np.testing.assert_allclose(shape,p[1:4],atol=1e-6)

    def test_sealed_and_veto(self):
        p=np.array([1000,.32,.32,0,500,0.,0.,5.,0.,140.])
        A,B,C,D=[j.v1.image(p,'sky',a) for a in (0,40,-30,90)]
        pair=j.freeze(A,B,40,6,None)
        self.assertEqual(pair['C'][0].encode(),j.v2.seal(A,B,40,6)[0])
        info=dict(group='sky',x=0,y=0,dx=5,dy=0)
        blank=j.v1.ref.model(p[:7])
        for c,d,expected in [(C,D,1),(blank,D,0),(C,blank,0)]:
            self.assertEqual(j.score(info,pair,c,d)['CD_hit'],expected)
        pair['D']=pair['C']
        with self.assertRaises(ValueError):
            j.score(info,pair,C,D)

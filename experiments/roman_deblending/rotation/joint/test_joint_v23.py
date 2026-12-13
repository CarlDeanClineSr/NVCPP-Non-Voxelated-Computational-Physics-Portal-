from pathlib import Path
import sys,unittest,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint_v23 as j
import numpy as np


class TestV23(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(j.N,1080)
        self.assertEqual({j.scene(i)[0]['seed'] for i in range(j.N)},set(range(104200000,104201080)))
        with self.assertRaises(ValueError):
            j.scene(j.N)

    def test_triple(self):
        p=np.array([1000,.32,.32,0,500,0.,0.,5.,0.,140.])
        A,B,C,D=[j.image(p,'sky',a) for a in (0,40,-30,90)]
        f=j.old.fit_ab(A,B,40,6,p[1:4])
        q=j.abc(A,B,C,40,6,np.array([.32,.32,0,3]),f)
        self.assertTrue(q['proposed'])
        self.assertGreater(min(j.old.assess(q,D,90,6).values()),10)
        self.assertLess(min(j.old.assess(q,j.old.model(p[:7]),90,6).values()),10)

    def test_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=j.one((Path(tmp),6))
            self.assertEqual(a['pixels'],b['pixels'])
            self.assertEqual(a['sha'],b['sha'])
            self.assertEqual(a['mode'],'matched')
            self.assertEqual(b['mode'],'regional')

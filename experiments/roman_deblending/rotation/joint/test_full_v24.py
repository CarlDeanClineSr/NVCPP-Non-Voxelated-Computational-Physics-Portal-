import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import score_full24 as s
import numpy as np


class DevelopmentTests(unittest.TestCase):
    def test_grid(self):
        info=[s.scene(i,False)[0] for i in range(1200)]
        self.assertEqual(len(set(r['seed'] for r in info)),1200)
        for group in s.GROUPS:
            self.assertEqual(sum(r['kind']==group for r in info),108)
        with self.assertRaises(ValueError):
            s.scene(1200,False)

    def test_pairing(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            s.fit((path,0))
            rows=s.score(path,0)
            self.assertEqual(len(rows),448)
            for mode in s.MODES:
                sub=[r for r in rows if r['mode']==mode]
                self.assertEqual(len({r['E_sha'] for r in sub if r['distance']==0}),1)
                self.assertEqual(len({r['D'] for r in sub if r['method']=='local'}),1)
                self.assertTrue(all(r['DE']<=r['D'] for r in sub))
            (path/'0000.fit').write_bytes(b'bad')
            with self.assertRaises(ValueError):
                s.fit((path,0))

    def test_interpolation(self):
        np.testing.assert_array_equal(s.cal.weights('local',s.p.ZERO),s.cal.weights('bilinear',s.p.ZERO))
        for d,dr,t in s.SHIFTS:
            np.testing.assert_allclose(s.cal.weights('bilinear',t)@s.cal.SITES,t,atol=1e-12)
            self.assertAlmostEqual(np.linalg.norm(t),d)

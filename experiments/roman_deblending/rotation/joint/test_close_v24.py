"""Small checks for the close-separation replay. No external data inputs."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import close_v24 as c
import numpy as np
from compare_close import gains
from swap_close import swap_fixed


class CloseTests(unittest.TestCase):
    def test_exact_aligned_renderer(self):
        for i in (122,168):
            info, truth, frame = c.f.scene(i,'aligned')
            for k in range(4):
                self.assertTrue(np.array_equal(c.render(info,truth,info['gap'],k)[0],frame(k)))
            for dr in c.det.DIRECTIONS:
                shift = c.det.shift(4,dr)
                image,_,_,primary,sky,ghost = c.render(info,truth,info['gap'],4,shift)
                np.testing.assert_array_equal(image,frame(4,shift))
                self.assertAlmostEqual(np.linalg.norm(sky-primary),info['gap'])
                self.assertAlmostEqual(np.linalg.norm(ghost-sky+shift),.3)

    def test_paired_noise_geometry(self):
        info, truth, _ = c.f.scene(122,'aligned')
        for gap in c.GAPS:
            a = c.render(info,truth,gap,4,c.det.shift(4,'SE'))
            b = c.render(info,truth,gap,4,c.det.shift(4,'SE'),noise_seed=137277900)
            self.assertFalse(np.array_equal(a[0],b[0]))
            for x,y in zip(a[1:],b[1:]):
                np.testing.assert_array_equal(x,y)
            self.assertAlmostEqual(np.linalg.norm(a[3]-a[4]),gap)

    def test_fixed_interchange(self):
        info,truth,frame = c.f.scene(122,'aligned')
        stars = c.cal.stars(info['seed'],info['noise'],truth)
        q = c.cal.estimate(stars,'local',c.p.ZERO)['q']
        fit = c.fit_abc([frame(j) for j in range(3)],info,
                        np.median([s['q'] for s in stars],axis=0),q)['abc']
        swapped = swap_fixed(fit)
        def predict(m,s):
            return c.p.prediction(m,'fixed',s,-90,q)
        np.testing.assert_allclose(predict(fit,c.p.ZERO),predict(swapped,c.p.ZERO),atol=1e-10)
        s = c.det.shift(4,'W')
        self.assertFalse(np.allclose(predict(fit,s),predict(swapped,s)))
        q = c.cal.estimate(stars,'bilinear',s)['q']
        comparison = gains(fit,frame(4,s),s,q,info['noise'])
        self.assertTrue(all(t<0 for t in comparison.values()))

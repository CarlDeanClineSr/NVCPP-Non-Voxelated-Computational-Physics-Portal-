"""Run python -m unittest test_compare in the companions directory."""
import unittest
from compare import np, model, simulate, compare


class Checks(unittest.TestCase):
    def test_derivative(self):
        p = np.array([1000,.3,.32,.04,500,0.,.3,250,2.,3.])
        numerical = np.stack([((model(p+e)-model(p-e))/2e-6).ravel()
                              for e in np.eye(10)*1e-6],1)
        np.testing.assert_allclose(model(p,True),numerical,atol=1e-6)

    def test_repeat_is_held_out(self):
        a,b,_ = simulate(999001,'pair',4,3)
        self.assertFalse(np.array_equal(a,b))
        u,_,p,q = compare(a,b)
        v,_,s,t = compare(a,2000-b)
        np.testing.assert_array_equal(p,s)
        np.testing.assert_array_equal(q,t)
        self.assertEqual(u['candidate'],v['candidate'])
        self.assertFalse(v['accepted'])

    def test_clear_pair_and_single(self):
        p = np.array([1000.,.32,.3,0,650,0,0,350,5,0])
        for params,expected in [(p,1),(p[:7],0)]:
            a = model(params)
            self.assertEqual(compare(a,a)[0]['accepted'],expected)

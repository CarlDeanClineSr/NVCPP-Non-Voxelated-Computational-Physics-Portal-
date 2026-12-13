from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint_v22 as j
import numpy as np
import unittest


class TestWings(unittest.TestCase):
    def test_derivative(self):
        p=np.array([1000,.31,.3,.04,500,.3,-.1,3,4,50,70])
        for beta in (1.9,3.):
            fn=lambda x:j.image(x,'mixed',40,beta=beta)
            dx=1e-5*np.eye(len(p))
            num=np.column_stack([((fn(p+d)-fn(p-d))/2e-5).ravel() for d in dx])
            np.testing.assert_allclose(num,j.image(p,'mixed',40,True,beta),atol=2e-7)

    def test_star(self):
        p=np.array([1000,.31,.3,.04,2000,.3,-.1])
        for beta in (1.9,3.):
            x=j.model(p,beta=beta)
            q,_,_=j.flexible([x]*5,6)
            np.testing.assert_allclose(q,[.31,.3,.04,beta],atol=1e-6)

    def test_legacy(self):
        info,frame,_=j.scene(0)
        a,n=info['angle'],info['noise']
        A,B=frame(0),frame(1)
        self.assertEqual(j.fit_ab(A,B,a,n),j.v1.fit_ab(A,B,a,n))
        for shape in (None,[.3,.32,.03]):
            pair=j.prev.freeze(A,B,a,n,shape)
            f=j.v1.fit_ab(A,B,a,n,shape)
            q=j.v2.decide(f,a)['sky']
            f.update(beta=3.,proposed=q['status']=='yes',template=q['model'])
            for k,tag,t in [(2,'C',-30),(3,'D',90)]:
                raw,h=pair[tag]
                self.assertEqual(j.assess(f,frame(k),t,n),j.v2.confirm(raw.encode(),h,frame(k))['gains'])

    def test_fresh(self):
        self.assertEqual(j.N,756)
        self.assertEqual({j.scene(i)[0]['seed'] for i in range(j.N)},set(range(97200000,97200756)))
        with self.assertRaises(ValueError):
            j.scene(j.N)

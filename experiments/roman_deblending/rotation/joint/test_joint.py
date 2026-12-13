import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import development as dev
import joint_fit as jf
import numpy as np


class JointTests(unittest.TestCase):
    def test_jacobian(self):
        for name,n in zip(jf.NAMES,[7,10,10,11]):
            p=np.array([1000,.31,.29,.04,440,0,.4,-3,4,150,70])[:n]
            dx=np.eye(n)*1e-5
            num=np.column_stack([((jf.image(p+h,name,31)-jf.image(p-h,name,31))/2e-5).ravel() for h in dx])
            np.testing.assert_allclose(jf.image(p,name,31,True),num,atol=2e-7)

    def test_baseline(self):
        for i in [1,2,12,37]:
            _,a,n,_,frame,_=dev.scene(i)
            A,B=frame(0),frame(1)
            # Previous implementation uses a global angle table.
            prior=jf.ref.ANGLES
            try:
                jf.ref.ANGLES=(a,)
                old=jf.ref.classify(A,[[B]],n)[0][2]
            finally:
                jf.ref.ANGLES=prior
            self.assertEqual(old,jf.sequential(A,B,a,n)['choice'])

    def test_ideal_models(self):
        for name,k in zip(jf.NAMES,[7,10,10,11]):
            p=np.array([1000,.31,.29,.04,600,0,.4,-3,5,150,70])[:k]
            A,B=[jf.image(p,name,a) for a in (0,45)]
            result=jf.fit_ab(A,B,45)
            self.assertEqual(result['choice'],name)
            self.assertEqual(result['fits'][name]['k'],k)
            self.assertAlmostEqual(sum(f['approx_bic_weight'] for f in result['fits'].values()),1)
            if name=='sky':
                self.assertEqual(jf.fit_ab(A,A,0)['choice'],'uncertain')
                blob,digest=jf.seal(A,B,45)
                self.assertEqual(jf.confirm(blob,digest,jf.image(p,name,-30))['joint'][0],'sky')
                self.assertEqual(jf.confirm(blob,digest,jf.image(p[:7],'single',-30))['joint'][0],'uncertain')
                with self.assertRaises(ValueError):
                    jf.confirm(blob+b' ',digest,A)

    def test_width(self):
        p=np.array([1000,.32,.32,0,500,0.,0.,4.,2.,100.])
        A,B=[jf.image(p,'sky',a) for a in (0,30)]
        fit=jf.fit_ab(A,B,30,shape=(.32,.32,0))
        self.assertEqual(fit['choice'],'sky')
        self.assertEqual(fit['fits']['sky']['k'],7)
        self.assertLess(fit['fits']['sky']['bic'],jf.fit_ab(A,B,30,shape=(.28,.28,0))['fits']['sky']['bic'])

    def test_stop_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            rows=dev.block((folder,0))
            marker=folder/'block-00.sha256'
            marker.unlink()
            self.assertEqual(rows,dev.block((folder,0)))
            self.assertEqual(rows,dev.block((folder,0)))
            (folder/'000.ab').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                dev.block((folder,0))

    def test_bad_pixels_and_range(self):
        with self.assertRaises(ValueError):
            jf.fit_ab(np.full((27,27),np.nan),np.zeros((27,27)),30)
        with self.assertRaises(ValueError):
            dev.scene(91000001)

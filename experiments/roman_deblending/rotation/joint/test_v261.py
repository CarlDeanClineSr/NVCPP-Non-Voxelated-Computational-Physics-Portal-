"""Unit checks use synthetic values and geometry only."""
import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import identity_v261 as s
from schedule_v261 import check,rows,base
from motion_runner import np

def model(x=0.,dx=3.,amp=15):
    fits={}
    for name,bic in [('fixed',80),('sky',50),('single',120),('mixed',90)]:
        z=[1000,.3,.3,0.,100.,x,0.]
        if name!='single':z.extend([dx,0.,amp if name=='fixed' else 15.])
        if name=='mixed':z.append(2.)
        fits[name]=dict(bic=bic,p=z,boundary=[],ok=True)
    return dict(fits=fits,beta=3.,template='sky',proposed=True)

def score(gain,other,track=15):
    checks=s.j.decisions(gain>10,1.,other,track)
    return dict(E_fixed=gain,swapped=other,E_single=30.,D_single=24.,D_fixed=18.,
                local=1.,track=track,**checks)

class Identity(unittest.TestCase):
    def test_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'pilot.csv'
            base.write(file,rows())
            self.assertEqual(len(check(file)),24)
            file.write_bytes(file.read_bytes().replace(b'150281',b'150279'))
            with self.assertRaises(ValueError):check(file)

    def test_centroid(self):
        y,x=np.mgrid[-13:14,-13:14]
        blob=1000+80*np.exp(-.5*((x-1)**2+y*y))
        np.testing.assert_allclose(s.centroid([blob]*3),[1,0],atol=1.e-8)
        self.assertIsNone(s.centroid(np.ones((3,27,27))))
        with self.assertRaises(ValueError):s.centroid([blob]*4)

    def test_order(self):
        for f,status in [(model(),'anchored'),(model(dx=.6),'both_near'),
                         (model(x=3.,dx=2.),'neither_near'),(model(x=3.,dx=-3.),'fainter_near'),
                         (model(amp=100.),'equal_peaks')]:
            a=s.prepare(f,np.zeros(2),10)
            b=s.prepare(s.swap_fixed(f),np.zeros(2),10)
            self.assertEqual(a['anchor_status'],status)
            self.assertEqual(a['anchor_status'],b['anchor_status'])
            self.assertEqual(a['proposal'],b['proposal'])
            np.testing.assert_allclose(a['canonical']['fits']['fixed']['p'],
                                       b['canonical']['fits']['fixed']['p'],atol=1.e-12)

    def test_threshold_and_fallback(self):
        for x in [-1.,10.,10.01]:
            for y in [5.,1000.]:
                a=s.resolve(score(x,y),score(y,x),True,True)
                b=s.resolve(score(y,x),score(x,y),True,True)
                self.assertEqual(a['stable'],b['stable'])
                self.assertEqual(a['stable']['T'],int(min(x,y)>10))
                self.assertEqual(a['ambiguous'],(x>10)!=(y>10))
                self.assertEqual(a['minimum'],min(x,y,18))
                self.assertFalse(s.resolve(score(x,y),score(y,x),False,True)['stable']['T'])
        self.assertEqual(s.resolve({}, {}, False, False)['outcome'],'no_proposal')

    def test_fixed_winner(self):
        f=model()
        f['fits']['fixed']['bic']=20
        f['proposed']=False
        a=s.prepare(f,np.zeros(2),10)
        b=s.prepare(s.swap_fixed(f),np.zeros(2),10)
        self.assertEqual(a['proposal'],b['proposal'])
        self.assertEqual(a['proposal']['sky']['status'],'no')

import math,unittest
from roman_pointing import rotate,deaberrate,solve,sep_arcsec

class RomanPointingTests(unittest.TestCase):
    def test_active_scalar_last_quaternion(self):
        a=math.sqrt(.5);v=rotate([0,0,a,a],[1,0,0])
        self.assertAlmostEqual(v[0],0);self.assertAlmostEqual(v[1],1)
        self.assertAlmostEqual(v[2],0)
    def test_zero_velocity_identity(self):
        self.assertEqual(deaberrate([1,0,0],[0,0,0]),[1,0,0])
        sky,apparent=solve([0,0,0,1],[0,0,0])
        self.assertEqual(sky,apparent)
        self.assertAlmostEqual(sky[0],0);self.assertAlmostEqual(sky[1],0);self.assertAlmostEqual(sky[2],0)
    def test_inverse_aberration_round_trip(self):
        v=[-30.6,-2.7,-1.2];u=[.6,.8,0]
        apparent=deaberrate(u,[-x for x in v]);s=deaberrate(apparent,v)
        for a,b in zip(s,u):self.assertAlmostEqual(a,b,places=13)
    def test_real_exposure_consistency(self):
        # Archived metadata case r0140001063001001003_0002_wfi01_f146.
        q=[.7429875067821203,.27580302101158166,.1586411283454008,.588842297023]
        v=[-30.61550790876261,-2.735245754403745,-1.246904673355359]
        ref=[36.79855567474397,-5.109552071123017,255.0952311511657]
        actual,apparent=solve(q,v)
        self.assertLess(sep_arcsec(actual,ref),.01)
        self.assertLess(abs((actual[2]-ref[2])*3600),.01)
        self.assertGreater(sep_arcsec(apparent,ref),10)
if __name__=="__main__":unittest.main()

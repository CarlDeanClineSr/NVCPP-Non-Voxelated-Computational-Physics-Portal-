import math, unittest
from datetime import datetime,timedelta,timezone
from attitude_motion import motion

def sample(t,angle,sign=1):
    x=math.radians(angle)/2
    base=datetime(2026,12,26,12,0,tzinfo=timezone.utc)
    return {"time":(base+timedelta(seconds=t)).isoformat(),"q":[0,0,sign*math.sin(x),sign*math.cos(x)]}

class MotionTests(unittest.TestCase):
    def test_sign_and_sustained_rotation(self):
        data=[sample(i*.25,i*.005,(-1)**i) for i in range(21)]
        r=motion(data,.01,2)
        self.assertAlmostEqual(r["end_rotation_deg"],.1)
        self.assertAlmostEqual(r["peak_rate_deg_s"],.02)
        self.assertEqual(len(r["events"]),1)
        self.assertEqual(r["events"][0]["duration_s"],5)
    def test_gap_excluded_and_splits_events(self):
        data=[sample(0,0),sample(.25,.005),sample(.5,.01),sample(10,5),sample(10.25,5.005),sample(10.5,5.01)]
        r=motion(data,.01,.25)
        self.assertEqual(r["excluded_interval_count"],1)
        self.assertEqual(len(r["events"]),2)
        self.assertIsNone(r["trace"][3]["rate_deg_s"])
        self.assertLess(r["peak_rate_deg_s"],.021)
    def test_short_event_discarded(self):
        data=[sample(0,0),sample(.25,.005),sample(.5,.005),sample(.75,.005)]
        self.assertEqual(motion(data,.01,2)["events"],[])
    def test_empty(self):
        self.assertEqual(motion([])["status"],"insufficient_samples")
if __name__=="__main__":unittest.main()

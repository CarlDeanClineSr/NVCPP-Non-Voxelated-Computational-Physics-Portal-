import unittest
from datetime import datetime, timezone
from collect import roman_rows,jwst_rows,horizons_state,angular,unit,cross,dot,alerts_for

T=lambda s:datetime.fromisoformat(s.replace("Z","+00:00"))
LO=T("2026-12-26T00:00:00Z")
HI=T("2027-01-03T00:00:00Z")

class MonitorTests(unittest.TestCase):
    def test_roman(self):
        raw=b"""<table><tr><th>ID</th><th>Status</th><th>Target(s)</th><th>Templates</th><th>Start Time (UT)</th><th>End Time (UT)</th></tr><tr><td>1400.1.1.1</td><td>Executed</td><td>XMM-LSS<br></td><td>WFI_IMAGING</td><td>Dec 26, 2026 01:00:00</td><td>Dec 26, 2026 02:00:00</td></tr><tr><td>1400.1.2.1</td><td>Scheduled</td><td>Other</td><td>WFI</td><td>Dec 20, 2026 01:00:00</td><td>Dec 20, 2026 02:00:00</td></tr></table>"""
        rows=roman_rows(raw,"1400",LO,HI,"https://example.com")
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["status"],"executed");self.assertIn("nominal",rows[0]["coordinate_kind"])
    def test_unexpected_roman_schema(self):
        with self.assertRaises(ValueError):roman_rows(b"<html>unavailable</html>","1400",LO,HI,"")
    def test_jwst_versions_and_placeholders(self):
        obs={"id":"a","external_observation_id":"1:1:1","object_name":"moving","date_range":{"begin":"2026-12-27T00:00:00","end":"2026-12-27T01:00:00"},"pointing_position":{"ra":0.0001,"dec":0.0001},"instrument_id":"i","status":"planned"}
        s={"name":"week","status":"planned","fidelity":"low","id":"old","created_on":"2026-12-23","observations":[obs]}
        t={**s,"id":"new","created_on":"2026-12-24"}
        rows=jwst_rows({"items":[s,t]},{"i":"NIRCam"},LO,HI)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["schedule_id"],"new");self.assertIsNone(rows[0]["ra_deg"])
    def test_horizons(self):
        s=horizons_state(b'{"result":"Target body name: JWST (-170)\\n$$SOE\\n2461401.0, A.D. 2026-Dec-26, 1, 2, 3, 4, 5, 6,\\n$$EOE"}')
        self.assertEqual(s["position"],[1,2,3])
        with self.assertRaises(ValueError):horizons_state(b'{"error":"not found"}')
    def test_geometry_math(self):
        self.assertEqual(cross([1,0,0],[0,1,0]),[0,0,1])
        self.assertAlmostEqual(dot(unit([3,4,0]),unit([3,4,0])),1.0)
        self.assertAlmostEqual(angular({"ra_deg":359,"dec_deg":0},{"ra_deg":1,"dec_deg":0}),2)
    def test_revision(self):
        old={"mission":"JWST","id":"1","source":"ACROSS","start":"2026-12-26T01:00:00Z","end":"2026-12-26T02:00:00Z","status":"planned","ra_deg":None}
        new={**old,"start":"2026-12-26T01:20:00Z"}
        result=alerts_for([new],{"observations":[old]},LO,HI)
        self.assertEqual(result[0]["type"],"schedule revision")
if __name__=="__main__":unittest.main()

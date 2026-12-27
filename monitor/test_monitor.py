import json, math, unittest
from datetime import datetime, timezone
from collect import roman_rows,jwst_rows,horizons_state,angular,unit,cross,dot,alerts_for,schedule_comparison
from attitude import qangle, scalar_series, jwst_series, sample_attitude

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
    def test_quaternion_angle_sign_and_small_rotation(self):
        self.assertEqual(qangle([0,0,0,1],[0,0,0,-1]),0)
        a=math.radians(.001)/2
        self.assertAlmostEqual(qangle([0,0,0,1],[math.sin(a),0,0,math.cos(a)]),.001,places=10)
        self.assertAlmostEqual(qangle([0,0,0,1],[0,0,1,0]),180)
    def test_edp_boundaries_and_csv(self):
        start=T("2026-12-27T12:00:00Z");end=T("2026-12-27T12:00:10Z")
        mnemonic="SCF_AC_SDR_QBJ_1"
        raw=json.dumps({"TlmMnemonic":mnemonic,"Data":[{"ObsTime":"2026-12-27T11:59:59.903","EUValue":0.1},{"ObsTime":"2026-12-27T12:00:01.153","EUValue":0.2},{"ObsTime":"2026-12-27T12:00:10","EUValue":0.3}]}).encode()
        data,c=scalar_series(raw,mnemonic,start,end)
        self.assertEqual(c,{"returned":3,"in_window":1,"before":1,"after":1,"invalid":0})
        self.assertEqual(list(data.values()),[.2])
        csv=b"theTime,MJD,euvalue,sqldataType\n2026-12-27 11:59:59.994000,0,0.1,float\n2026-12-27 12:00:00.250000,0,0.2,float\n"
        self.assertEqual(jwst_series(csv,start,end)[1]["in_window"],1)
    def test_no_bracket_substitution(self):
        class Capture:
            def get(self,name,url):
                return b'{"TlmMnemonic":"SCF_AC_SDR_QBJ_1","Data":[{"ObsTime":"2026-12-27T11:59:59.903","EUValue":0.1}]}'
        w=sample_attitude(Capture(),"Roman",T("2026-12-27T12:00:00Z"),"test")
        self.assertEqual(w["status"],"unavailable");self.assertEqual(w["samples"],[])
    def test_exact_join_and_norm(self):
        class Capture:
            def get(self,name,url):
                i=int(name[-1]);v=1 if i==4 else 0
                return json.dumps({"TlmMnemonic":f"SCF_AC_SDR_QBJ_{i}","Data":[{"ObsTime":"2026-12-27T12:00:01.153","EUValue":v},{"ObsTime":f"2026-12-27T12:00:02.{i}","EUValue":v},{"ObsTime":"2026-12-27T12:00:03.153","EUValue":1}]}).encode()
        w=sample_attitude(Capture(),"Roman",T("2026-12-27T12:00:00Z"),"test")
        self.assertEqual(w["sample_count"],1);self.assertEqual(w["common_timestamps"],2);self.assertEqual(w["invalid_norm_count"],1)
    def test_shared_window_comparison(self):
        st=[{"mission":"JWST","source":"NASA ACROSS","status":"ok","url":"https://example.com"}]
        def row(i,a,b):return {"mission":"JWST","source":"NASA ACROSS","id":i,"start":a,"end":b}
        common=row("common","2026-12-27T12:00:00Z","2026-12-27T13:00:00Z")
        old={"captured_at":"2026-12-26T15:00:00Z","window_start":"2026-12-26T00:00:00Z","window_end":"2027-01-02T00:00:00Z","source_status":st,"observations":[common,row("expired","2026-12-26T01:00:00Z","2026-12-26T02:00:00Z"),row("removed","2026-12-28T01:00:00Z","2026-12-28T02:00:00Z")]}
        new={"captured_at":"2026-12-27T15:00:00Z","window_start":"2026-12-26T15:00:00Z","window_end":"2027-01-03T00:00:00Z","source_status":st,"observations":[common,row("added","2026-12-29T01:00:00Z","2026-12-29T02:00:00Z"),row("new-edge","2027-01-02T01:00:00Z","2027-01-02T02:00:00Z")]}
        d=schedule_comparison(old,new)
        self.assertEqual(d["unchanged"],1);self.assertEqual([x["id"] for x in d["newly_returned"]],["added"]);self.assertEqual([x["id"] for x in d["not_returned"]],["removed"])
        d=schedule_comparison(old,{**new,"source_status":[{**st[0],"status":"error"}]})
        self.assertEqual(d["status"],"unavailable");self.assertEqual(d["not_returned"],[])
if __name__=="__main__":unittest.main()


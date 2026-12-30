import json, math, unittest
from datetime import datetime, timezone
from unittest.mock import Mock
from collect import capture_webb_visit
from collect import roman_rows,jwst_rows,webb_visit,horizons_state,angular,unit,cross,dot,alerts_for,schedule_comparison
from attitude import qangle, scalar_series, jwst_series, sample_attitude

T=lambda s:datetime.fromisoformat(s.replace("Z","+00:00"))
LO=T("2026-12-26T00:00:00Z")
HI=T("2027-01-03T00:00:00Z")

class WebbVisitTests(unittest.TestCase):
    visit = "12498:5:1"
    header = b"""<tr><th>Observation</th><th>Visit</th><th><a>Status</a></th>
        <th>Target(s)</th><th>Templates</th><th>Hours</th>"""
    row = b"""<tr><td>5</td><td>1</td><td>Scheduled</td><td>LHS_1140<br></td>
        <td>MIRI Imaging<br></td><td>11.56</td>
        <td>Dec 30, 2026 20:20:20</td><td>Dec 31, 2026 04:22:40</td></tr>"""
    report = (b"<h1>Visit Status Report for JWST 12498</h1><table>" + header +
        b"<th>Start Time (UT)</th><th>End Time (UT)</th></tr>" + row +
        b"</table><table>" + header + b"""<th>Plan Windows</th></tr>
        <tr><td>6</td><td>1</td><td>Implementation</td><td>LHS_1140<br></td>
        <td>MIRI Imaging<br></td><td>11.57</td>
        <td>Jun 21, 2027 - Jun 21, 2027 (2027.172 - 2027.172)</td></tr></table>""")

    def test_visit_times(self):
        for status in ("Scheduled", "Executed", "Collecting", "Archived"):
            with self.subTest(status=status):
                data = self.report.replace(b"Scheduled", status.encode())
                v = webb_visit(data, "12498:005:001")
                self.assertEqual((v["id"], v["status"], v["target"], v["instrument"]),
                                 (self.visit, status, "LHS_1140", "MIRI Imaging"))
                self.assertEqual(v["timing_kind"], "scheduled" if status == "Scheduled" else "actual")
                self.assertEqual((v["start"], v["end"]), ("2026-12-30T20:20:20Z", "2026-12-31T04:22:40Z"))

    def test_plan_windows_and_unknown_status_are_untimed(self):
        report = self.report.replace(b"Scheduled", b"Unknown")
        for visit, status in (("12498:6:1", "Implementation"), (self.visit, "Unknown")):
            with self.subTest(status=status):
                v = webb_visit(report, visit)
                self.assertEqual((v["status"], v["timing_kind"], v["start"], v["end"]),
                                 (status, "unavailable", None, None))

    def test_invalid_or_absent_visit(self):
        for visit in ("12498:5", "12498:five:1", "12498:0:1", "12498:5:-1",
                      "12498:5:2", "12499:5:1"):
            with self.subTest(visit=visit), self.assertRaises(ValueError):
                webb_visit(self.report, visit)

    def test_invalid_report(self):
        for old, new in ((self.row, self.row * 2), (b"Scheduled", b""),
                         (b"20:20:20", b"invalid"), (b"Dec 31", b"Dec 30")):
            with self.subTest(field=old), self.assertRaises(ValueError):
                webb_visit(self.report.replace(old, new), self.visit)

    def test_capture_is_bounded_and_errors_do_not_confirm_execution(self):
        cap = Mock()
        cap.get.return_value = self.report
        pin = capture_webb_visit(cap, "12498:005:001")
        cap.get.assert_called_once_with("jwst_visits_12498",
                                        "https://www.stsci.edu/jwst-program-info/visits/?program=12498")
        self.assertEqual(pin["status"], "Scheduled")
        self.assertIsNotNone(T(pin["checked_at"]).tzinfo)
        cap.get.side_effect = TimeoutError("timeout")
        failed = capture_webb_visit(cap, self.visit)
        self.assertEqual(failed["id"], self.visit)
        self.assertEqual(failed["error"], "timeout")
        self.assertNotIn("status", failed)
        self.assertNotIn("start", failed)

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


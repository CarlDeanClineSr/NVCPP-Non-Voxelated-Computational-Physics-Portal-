import unittest
from correlate_roman_motion import correlate

class CorrelationTests(unittest.TestCase):
    def test_gap_vs_overlap(self):
        def exposure(name,a,b):
            return dict(fileSetName=name,program=1400,detector="WFI01",exposure_start_time=a,exposure_end_time=b,ra_v1=20.0,dec_v1=10.0,dither_primary_name="TEST")
        def t(s): return "2026-12-27T12:00:"+s+"Z"
        rows=[exposure("one",t("00"),t("10")),exposure("two",t("20"),t("30"))]
        events=[dict(start=t("12"),end=t("16"),net_rotation_deg=.1),dict(start=t("21"),end=t("25"),net_rotation_deg=.2)]
        result=correlate(events,rows)
        self.assertEqual(result["between_exposures_count"],1)
        self.assertEqual(result["pairs"][0]["seconds_after_previous_end"],2)
        self.assertEqual(result["pairs"][1]["overlapping_exposures"],["two"])
    def test_missing_flanking_exposure(self):
        e=dict(start="2026-12-27T12:00:00Z",end="2026-12-27T12:00:05Z",net_rotation_deg=.1)
        self.assertEqual(correlate([e],[])["between_exposures_count"],0)

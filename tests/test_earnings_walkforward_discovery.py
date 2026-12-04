from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from earnings_walkforward_discovery import apply_method


class WalkforwardDiscoveryTests(unittest.TestCase):
    def test_applies_only_requested_frozen_method(self):
        cik="CIK0000000001"; q={"cik":cik,"cutoff":"2026-01-01","target_id":"T001","title":"Revenue for three months ended December 31, 2025","unit":"USD millions"}
        packet={"standard":q,"facts":{"historical_observations":[{"historical_period_end":f"{y}-12-31","months":3,"normalized_number":str(v*1000),"reported_scale":"thousand","measure":"revenue"} for y,v in zip(range(2021,2025),(10,20,30,40))]}}
        parent={cik:{"predictions":[{"target_id":"T001","predicted_value":"44"}]}}
        candidate,audit=apply_method({cik:{"T001":packet}},parent,"walkforward_linear_trend")
        self.assertEqual(candidate[cik]["predictions"][0]["predicted_value"],"50")
        self.assertTrue(audit[cik]["T001"]["changed"])

    def test_unknown_method_rejected(self):
        with self.assertRaisesRegex(ValueError,"Frozen"):
            apply_method({}, {}, "unknown")


if __name__=="__main__": unittest.main()

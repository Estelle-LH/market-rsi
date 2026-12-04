from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_forecast_bridge_discovery as discovery


class ForecastBridgeDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.cik = "CIK0000000001"
        self.parent = {self.cik: {"predictions": [
            {"target_id": "T001", "predicted_value": "100"},
            {"target_id": "T002", "predicted_value": "200"},
        ]}}
        q1 = {"cik": self.cik, "cutoff": "2026-01-01", "target_id": "T001",
              "title": "Revenue for the three months ended 2025-12-31",
              "unit": "USD millions"}
        q2 = {"cik": self.cik, "cutoff": "2026-01-01", "target_id": "T002",
              "title": "Cash flow for the six months ended 2025-12-31",
              "unit": "USD millions"}
        self.packets = {self.cik: {
            "T001": {"standard": q1, "outlook": [{
                "kind": "direct management range", "forecast_period_end": "2025-12-31",
                "months": 3, "requested_unit": "USD millions", "central_value": "120",
                "filing": "filings/a.md", "filing_sha256": "a" * 64,
                "operands": [{"amounts": ["110", "130"]}],
            }], "bridge": None},
            "T002": {"standard": q2, "outlook": [], "bridge": {
                "period_end": "2025-12-31", "months": 6, "unit": "USD millions",
                "earlier_current_year": {"numeric": "60", "path": "filings/b.md"},
                "prior_seasonal_quarter": "40",
                "prior_year_full_period": {"numeric": "120"},
                "prior_year_interim": {"numeric": "40"},
                "scenarios": {"seasonal": "100", "growth_adjusted": "180"},
            }},
        }}

    def test_each_mechanism_isolated(self):
        guidance, _ = discovery.apply_policy(
            self.packets, self.parent, ("management_guidance",))
        seasonal, _ = discovery.apply_policy(
            self.packets, self.parent, ("seasonal_bridge",))
        self.assertEqual([row["predicted_value"] for row in guidance[self.cik]["predictions"]],
                         ["120", "200"])
        self.assertEqual([row["predicted_value"] for row in seasonal[self.cik]["predictions"]],
                         ["100", "100"])

    def test_combination_is_union_not_arithmetic_blend(self):
        candidate, audit = discovery.apply_policy(
            self.packets, self.parent, ("management_guidance", "growth_adjusted_bridge"))
        self.assertEqual([row["predicted_value"] for row in candidate[self.cik]["predictions"]],
                         ["120", "180"])
        self.assertTrue(audit[self.cik]["T001"]["changed"])
        self.assertEqual(audit[self.cik]["T002"]["selected_mechanism"],
                         "growth_adjusted_bridge")

    def test_ambiguous_cash_flow_sign_is_excluded(self):
        self.packets[self.cik]["T002"]["bridge"]["cash_flow_presentation"] = {}
        candidate, audit = discovery.apply_policy(
            self.packets, self.parent, ("seasonal_bridge",))
        self.assertEqual(candidate[self.cik]["predictions"][1]["predicted_value"], "200")
        self.assertEqual(audit[self.cik]["T002"]["eligible_count"], 0)

    def test_unfrozen_mechanism_set_rejected(self):
        with self.assertRaisesRegex(ValueError, "Frozen"):
            discovery.apply_policy(self.packets, self.parent,
                                   ("management_guidance", "growth_adjusted_bridge", "seasonal_bridge"))


if __name__ == "__main__":
    unittest.main()

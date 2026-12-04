from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from earnings_public_forecast_candidates import build_forecast_candidates


def question(title="Revenue for the three months ended 2025-12-31",
             unit="USD millions"):
    return {"cik": "CIK0000000001", "cutoff": "2026-01-01", "target_id": "T001",
            "title": title, "unit": unit}


def packet(q):
    return {"standard": q, "outlook": [], "bridge": None}


class PublicForecastCandidateTests(unittest.TestCase):
    def test_recomputes_exact_management_range_midpoint(self):
        q = question()
        p = packet(q)
        p["outlook"] = [{
            "kind": "direct management range", "forecast_period_end": "2025-12-31",
            "months": 3, "requested_unit": "USD millions", "central_value": "15",
            "filing": "filings/example.md", "filing_sha256": "a" * 64,
            "operands": [{"amounts": ["10", "20"]}],
        }]
        rows = build_forecast_candidates(question=q, packet=p)
        self.assertEqual([(row["mechanism"], row["value"]) for row in rows],
                         [("management_guidance", "15")])

    def test_recomputes_guidance_margin(self):
        q = question("Gross margin for the three months ended 2025-12-31",
                     "percent of net revenue")
        p = packet(q)
        p["outlook"] = [{
            "kind": "implied GAAP gross margin at guidance midpoints",
            "forecast_period_end": "2025-12-31", "months": 3,
            "requested_unit": "percent of net revenue", "central_value": "60",
            "filing": "filings/example.md", "filing_sha256": "b" * 64,
            "operands": [{"amounts": ["90", "110"]}, {"amounts": ["35", "45"]}],
        }]
        self.assertEqual(build_forecast_candidates(question=q, packet=p)[0]["value"], "60.0")

    def test_builds_two_reproducible_period_bridges(self):
        q = question("Cash flow for the six months ended 2025-12-31", "USD millions")
        p = packet(q)
        p["bridge"] = {
            "period_end": "2025-12-31", "months": 6, "unit": "USD millions",
            "earlier_current_year": {"numeric": "30", "path": "filings/a.md"},
            "prior_seasonal_quarter": "10",
            "prior_year_full_period": {"numeric": "60"},
            "prior_year_interim": {"numeric": "20"},
            "scenarios": {"seasonal": "40", "growth_adjusted": "90"},
        }
        self.assertEqual([(row["mechanism"], row["value"])
                          for row in build_forecast_candidates(question=q, packet=p)],
                         [("seasonal_bridge", "40"), ("growth_adjusted_bridge", "90")])

    def test_rejects_period_unit_and_arithmetic_mismatch(self):
        q = question()
        p = packet(q)
        p["outlook"] = [{
            "kind": "direct management range", "forecast_period_end": "2025-09-30",
            "months": 3, "requested_unit": "USD thousands", "central_value": "99",
            "operands": [{"amounts": ["10", "20"]}],
        }]
        self.assertEqual(build_forecast_candidates(question=q, packet=p), [])

    def test_requires_packet_question_identity(self):
        q = question()
        p = packet(question(unit="USD thousands"))
        with self.assertRaisesRegex(ValueError, "differs"):
            build_forecast_candidates(question=q, packet=p)


if __name__ == "__main__":
    unittest.main()

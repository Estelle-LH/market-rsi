from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from earnings_public_walkforward_candidates import build_walkforward_candidates


def question():
    return {"cik": "CIK0000000001", "cutoff": "2026-01-01", "target_id": "T001",
            "title": "Revenue for the three months ended December 31, 2025",
            "unit": "USD millions"}


def packet(values, measure="segment / revenue"):
    q = question()
    years = range(2021, 2021 + len(values))
    return {"standard": q, "facts": {"historical_observations": [
        {"historical_period_end": f"{year}-12-31", "months": 3,
         "normalized_number": str(value * 1000), "reported_scale": "thousand",
         "measure": measure}
        for year, value in zip(years, values)
    ]}}


class PublicWalkforwardCandidateTests(unittest.TestCase):
    def test_linear_trend_requires_and_passes_two_strict_windows(self):
        p = packet([10, 20, 30, 40])
        rows = build_walkforward_candidates(question=question(), packet=p)
        linear = next(row for row in rows if row["mechanism"] == "walkforward_linear_trend")
        self.assertEqual(linear["value"], "50")
        self.assertEqual(linear["wins"], 2)

    def test_flat_or_irregular_series_does_not_beat_naive_baseline(self):
        self.assertEqual(build_walkforward_candidates(
            question=question(), packet=packet([10, 10, 10, 10])), [])

    def test_requires_four_same_period_same_measure_observations(self):
        self.assertEqual(build_walkforward_candidates(
            question=question(), packet=packet([10, 20, 30])), [])
        p = packet([10, 20, 30, 40])
        p["facts"]["historical_observations"][0]["measure"] = "other"
        self.assertEqual(build_walkforward_candidates(question=question(), packet=p), [])

    def test_scale_conversion_matches_target_unit(self):
        p = packet([1, 2, 3, 4])
        rows = build_walkforward_candidates(question=question(), packet=p)
        self.assertEqual(next(row for row in rows if row["mechanism"] ==
                              "walkforward_linear_trend")["value"], "5.0")


if __name__ == "__main__":
    unittest.main()

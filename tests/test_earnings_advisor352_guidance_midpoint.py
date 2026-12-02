import unittest
from decimal import Decimal as D

from earnings_advisor352_guidance_midpoint import (
    extract_growth_range,
    midpoint_forecast,
    prior_same_quarter,
)


class Advisor352GuidanceMidpointTests(unittest.TestCase):
    def test_extracts_exact_growth_range(self):
        events = [{"text": "Adjusted EBITDA growing even faster at 15-20%", "filing": "x"}]
        low, high, event = extract_growth_range(events)
        self.assertEqual((low, high), (D("15"), D("20")))
        self.assertEqual(event["filing"], "x")

    def test_requires_prior_same_quarter_semantics(self):
        rows = [{"measure": "Adjusted EBITDA", "months": 3,
                 "historical_period_end": "2024-12-31", "reported_scale": "thousand",
                 "normalized_number": "25609"}]
        value, _ = prior_same_quarter(rows)
        self.assertEqual(value, D("25609"))

    def test_midpoint_and_reporting_scale(self):
        midpoint, raw, rounded = midpoint_forecast("25609", "15", "20")
        self.assertEqual(midpoint, D("17.5"))
        self.assertEqual(raw, D("30090.575"))
        self.assertEqual(rounded, D("30000"))


if __name__ == "__main__":
    unittest.main()

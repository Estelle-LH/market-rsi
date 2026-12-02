import unittest
from decimal import Decimal as D

from earnings_advisor352_market_growth_persistence import (
    growth_forecast,
    historical_gate,
    one_match,
    CURRENT_ANNUAL_PATTERN,
)


class Advisor352MarketGrowthPersistenceTests(unittest.TestCase):
    def test_exact_evidence_match(self):
        text = "In Fiscal 2025, revenue from our electric utility market increased by 50%, or $92.4 million, to $279.0 million"
        self.assertEqual(one_match(text, CURRENT_ANNUAL_PATTERN, "x"),
                         (D("50"), D("92.4"), D("279.0")))

    def test_frozen_forecast(self):
        raw, rounded = growth_forecast("51.2", "50")
        self.assertEqual(raw, D("76.80"))
        self.assertEqual(rounded, D("75"))

    def test_historical_growth_beats_carry(self):
        forecast, growth_error, carry_error = historical_gate("40.7", "51.2", "18")
        self.assertEqual(forecast, D("48.026"))
        self.assertEqual(growth_error, D("3.174"))
        self.assertEqual(carry_error, D("10.5"))
        self.assertLess(growth_error, carry_error)


if __name__ == "__main__":
    unittest.main()

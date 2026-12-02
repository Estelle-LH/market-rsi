import unittest
from decimal import Decimal as D

from earnings_advisor352_contract_asset_trend import (
    extract_contract_asset,
    linear_forecast,
    round_multiple,
)


class Advisor352ContractAssetTrendTests(unittest.TestCase):
    def test_extracts_exact_balance(self):
        text = "As of September 30, 2025 the Company had net contract assets for projects recognized using the over time method totaling $99,700"
        self.assertEqual(extract_contract_asset(text, "September 30, 2025"), D("99700"))

    def test_frozen_backtest(self):
        forecast, slope = linear_forecast(["60229", "73402", "70159"])
        self.assertEqual(slope, D("4965"))
        self.assertEqual(forecast, D("77860"))
        self.assertLess(abs(forecast - D("99700")), abs(D("70159") - D("99700")))

    def test_frozen_current_forecast(self):
        forecast, slope = linear_forecast(["60229", "73402", "70159", "99700"])
        self.assertEqual(slope, D("11517"))
        self.assertEqual(forecast, D("104665"))
        self.assertEqual(round_multiple(forecast), D("104500"))


if __name__ == "__main__":
    unittest.main()

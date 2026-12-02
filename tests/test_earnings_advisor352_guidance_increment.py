from decimal import Decimal as D
import unittest

from earnings_advisor352_guidance_increment import (
    forecast,
    increment_guidance_ratios,
    rolling_backtest,
)


class GuidanceIncrementTests(unittest.TestCase):
    def setUp(self):
        self.first = ["17.844", "29.484", "31.799", "24.748"]
        self.half = ["37.736", "50.622", "57.487", "43.967"]
        self.guidance = ["120", "110", "105", "110"]

    def test_guidance_scaled_increment_beats_full_period_carry(self):
        rows, mae = rolling_backtest(self.first, self.half, self.guidance)
        self.assertEqual(len(rows), 2)
        self.assertLess(mae["guidance_increment"], mae["full_period_carry"])

    def test_current_kennametal_capex_forecast(self):
        ratios = increment_guidance_ratios(self.first, self.half, self.guidance)
        current = forecast("22.982", "90", ratios)
        self.assertGreater(current, D("39.4"))
        self.assertLess(current, D("39.6"))


if __name__ == "__main__":
    unittest.main()

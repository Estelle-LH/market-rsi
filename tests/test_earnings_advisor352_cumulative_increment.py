from decimal import Decimal as D
import unittest

from earnings_advisor352_cumulative_increment import (
    forecast,
    rolling_backtest,
    second_quarter_increments,
)


class CumulativeIncrementTests(unittest.TestCase):
    def setUp(self):
        self.first_quarter = ["7182", "8500", "5250", "5750"]
        self.first_half = ["13129", "12500", "14250", "16519"]

    def test_extracts_same_definition_second_quarter_increments(self):
        self.assertEqual(
            second_quarter_increments(self.first_quarter, self.first_half),
            [D("5947"), D("4000"), D("9000"), D("10769")],
        )

    def test_latest_increment_beats_trailing_median_in_rolling_backtest(self):
        increments = second_quarter_increments(self.first_quarter, self.first_half)
        rows, mae = rolling_backtest(increments)
        self.assertEqual(len(rows), 2)
        self.assertLess(mae["latest_increment"], mae["trailing_median"])

    def test_forecast_adds_latest_increment_to_current_first_quarter(self):
        increments = second_quarter_increments(self.first_quarter, self.first_half)
        self.assertEqual(forecast("7200", increments), D("17969"))


if __name__ == "__main__":
    unittest.main()

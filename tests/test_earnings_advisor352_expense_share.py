import unittest

from earnings_advisor352_expense_share import (
    guided_component_forecast,
    mean_absolute_error,
)


class GuidedExpenseShareTests(unittest.TestCase):
    def test_current_take_two_forecast_rounds_to_490(self):
        result = guided_component_forecast(
            "536.6", "1078.5", "980", "990", "1")
        self.assertEqual(result["rounded"], 490)

    def test_historical_allocation_beats_same_quarter_carry(self):
        histories = [
            ("136.019", "381.365", "378", "388"),
            ("444.4", "932.1", "897", "907"),
            ("334.6", "959.1", "826", "836"),
            ("461.3", "1025.1", "913", "923"),
        ]
        actuals = ["135.286", "446.7", "367.6", "388.9"]
        carries = ["139.906", "135.286", "446.7", "367.6"]
        forecasts = [
            guided_component_forecast(*row, quantum="0.001")["raw"]
            for row in histories
        ]
        self.assertLess(
            mean_absolute_error(forecasts, actuals),
            mean_absolute_error(carries, actuals),
        )

    def test_invalid_share_and_ranges_fail_closed(self):
        with self.assertRaises(ValueError):
            guided_component_forecast("2", "1", "1", "2")
        with self.assertRaises(ValueError):
            guided_component_forecast("1", "2", "3", "2")
        with self.assertRaises(ValueError):
            guided_component_forecast("1", "2", "1", "2", "0")


if __name__ == "__main__":
    unittest.main()

from decimal import Decimal as D
import unittest

from earnings_advisor352_cumulative_increment import (
    cumulative_bridge_backtest,
    forecast,
    median_increment_forecast,
    period_extension_backtest,
    period_extension_forecast,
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

    def test_median_bridge_beats_full_period_carry_for_kennametal_capex(self):
        first = ["39.345", "17.844", "29.484", "31.799", "24.748"]
        half = ["68.616", "37.736", "50.622", "57.487", "43.967"]
        rows, mae = cumulative_bridge_backtest(first, half)
        self.assertEqual(len(rows), 3)
        self.assertLess(mae["median_increment_bridge"], mae["full_period_carry"])
        increments = second_quarter_increments(first, half)
        self.assertEqual(
            median_increment_forecast("22.982", increments),
            D("44.120"),
        )

    def test_median_bridge_beats_full_period_carry_for_mesa_operating_cash(self):
        first = ["14023", "7746", "19715", "15704"]
        cumulative = ["29921", "15464", "31250", "34143"]
        rows, mae = cumulative_bridge_backtest(first, cumulative)
        self.assertEqual(len(rows), 2)
        self.assertEqual(mae["median_increment_bridge"], D("3588.5"))
        self.assertEqual(mae["full_period_carry"], D("9339.5"))
        increments = second_quarter_increments(first, cumulative)
        self.assertEqual(
            median_increment_forecast("10115", increments),
            D("23831.5"),
        )

    def test_median_bridge_reconstructs_brown_forman_operating_cash(self):
        first = ["41", "178", "20", "221"]
        cumulative = ["222", "387", "173", "401"]
        rows, mae = cumulative_bridge_backtest(first, cumulative)
        self.assertEqual(mae["median_increment_bridge"], D("21.5"))
        self.assertEqual(mae["full_period_carry"], D("221"))
        increments = second_quarter_increments(first, cumulative)
        self.assertEqual(
            median_increment_forecast("93", increments),
            D("273.5"),
        )

    def test_period_extension_beats_carry_for_uhaul_interest(self):
        # Each six-month cumulative plus its disclosed second quarter forecasts
        # the corresponding nine-month target by extending the latest quarter.
        observed = ["124541", "138716"]
        latest = ["63943", "71498"]
        target = ["191991", "215297"]
        rows, mae = period_extension_backtest(observed, latest, target)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["period_extension"], D("210214"))
        self.assertLess(mae["period_extension"], mae["prior_target_carry"])
        self.assertEqual(period_extension_forecast("172635", "90305"), D("262940"))

    def test_period_extension_rejects_misaligned_series(self):
        with self.assertRaises(ValueError):
            period_extension_backtest(["1", "2"], ["3"], ["4", "5"])


if __name__ == "__main__":
    unittest.main()

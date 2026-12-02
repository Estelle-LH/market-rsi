from decimal import Decimal as D
import unittest

from earnings_advisor352_sequential_ratio import (
    forecast,
    jackknife_forecast_range,
    latest_ratio_backtest,
    latest_ratio_forecast,
    rolling_ratio_backtest,
    sequential_ratios,
)


class SequentialRatioTests(unittest.TestCase):
    def setUp(self):
        self.q1 = ["8801", "12145", "15519", "19209"]
        self.q2 = ["9634", "13215", "16661", "19370"]

    def test_ratio_bridge_beats_prior_q2_carry(self):
        rows, mae = rolling_ratio_backtest(self.q1, self.q2)
        self.assertEqual(len(rows), 2)
        self.assertLess(mae["trailing_median_ratio"], mae["prior_q2_carry"])

    def test_current_napco_service_gross_profit_forecast(self):
        ratios = sequential_ratios(self.q1, self.q2)
        value = forecast("21153", ratios)
        self.assertGreater(value, D("22800"))
        self.assertLess(value, D("22950"))

    def test_rejects_zero_denominator(self):
        with self.assertRaises(ValueError):
            sequential_ratios(["1", "0", "3"], ["1", "2", "3"])

    def test_latest_ratio_tracks_the_observed_deceleration(self):
        ratios = sequential_ratios(self.q1, self.q2)
        rows, mae = latest_ratio_backtest(self.q1, self.q2)
        self.assertEqual(len(rows), 3)
        self.assertLess(mae["latest_ratio"], mae["prior_q2_carry"])
        current = latest_ratio_forecast("21153", ratios)
        self.assertGreater(current, D("21300"))
        self.assertLess(current, D("21350"))

    def test_cavco_ebitda_uses_robust_q1_to_q2_ratio(self):
        q1 = ["78075", "199284", "64752", "88448"]
        q2 = ["98724", "115483", "71862", "97449"]
        rows, mae = rolling_ratio_backtest(q1, q2)
        self.assertEqual(len(rows), 2)
        self.assertLess(mae["trailing_median_ratio"], mae["prior_q2_carry"])
        ratios = sequential_ratios(q1, q2)
        current = forecast("99918", ratios)
        self.assertGreater(current, D("110000"))
        self.assertLess(current, D("111000"))

    def test_digi_contract_liability_seasonal_ratio(self):
        september = ["21.6", "27.9", "36.8"]
        december = ["23.0", "35.0", "41.6"]
        rows, mae = rolling_ratio_backtest(september, december)
        self.assertEqual(len(rows), 1)
        self.assertLess(mae["trailing_median_ratio"], mae["prior_q2_carry"])
        ratios = sequential_ratios(september, december)
        current = forecast("48.2", ratios)
        self.assertGreater(current, D("54.4"))
        self.assertLess(current, D("54.6"))

    def test_mesa_biopharma_hardware_q2_to_q3_ratio(self):
        q2 = ["5988", "2475", "5168"]
        q3 = ["5844", "2672", "4534"]
        rows, mae = rolling_ratio_backtest(q2, q3)
        self.assertEqual(len(rows), 1)
        self.assertLess(mae["trailing_median_ratio"], mae["prior_q2_carry"])
        current = forecast("8129", sequential_ratios(q2, q3))
        self.assertGreater(current, D("7900"))
        self.assertLess(current, D("8000"))

    def test_mesa_calibration_gross_profit_q2_to_q3_ratio(self):
        q2 = ["6076", "6051", "6407", "7210"]
        q3 = ["6090", "5740", "7212", "8806"]
        rows, mae = rolling_ratio_backtest(q2, q3)
        self.assertEqual(len(rows), 2)
        self.assertLess(mae["trailing_median_ratio"], mae["prior_q2_carry"])
        current = forecast("8237", sequential_ratios(q2, q3))
        self.assertGreater(current, D("8700"))
        self.assertLess(current, D("8800"))
        stability = jackknife_forecast_range("8237", sequential_ratios(q2, q3))
        self.assertGreater(stability["minimum"], D("8200"))
        self.assertLess(stability["maximum"], D("9300"))
        self.assertEqual(len(stability["leave_one_out"]), 4)

    def test_jackknife_requires_four_ratios(self):
        with self.assertRaises(ValueError):
            jackknife_forecast_range("10", ["1", "2", "3"])


if __name__ == "__main__":
    unittest.main()

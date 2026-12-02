import unittest

from earnings_advisor352_mechanism_backtest import napco_backtest, oxygen_backtest


class Advisor352MechanismBacktestTests(unittest.TestCase):
    def test_napco_scaled_rule_beats_prior_december_carry(self):
        september = {2021: 1931, 2022: 2428, 2023: 2437, 2024: 3057}
        december = {2021: 1978, 2022: 2222, 2023: 2542, 2024: 3107}
        rows, maes = napco_backtest(september, december)
        self.assertEqual([row["year"] for row in rows], [2022, 2023, 2024])
        self.assertLess(maes["scaled_prior_december"], maes["carry_prior_december"])

    def test_oxygen_seasonal_rule_is_best(self):
        history = {
            2022: {"T005": {"actual": "12500", "carry": "14447",
                             "recent": "15447", "seasonal": "210177/13"}},
            2023: {"T005": {"actual": "14250", "carry": "9250",
                             "recent": "60841/6", "seasonal": "2245187/156"}},
            2024: {"T005": {"actual": "16519", "carry": "14750",
                             "recent": "36572/3", "seasonal": "307459/19"}},
        }
        _, maes = oxygen_backtest(history)
        self.assertLess(maes["seasonal"], maes["carry"])
        self.assertLess(maes["seasonal"], maes["recent"])


if __name__ == "__main__":
    unittest.main()

import unittest
from fractions import Fraction as F

from earnings_advisor352_interest_backtest import rolling_backtest, three_point_linear_forecast


class Advisor352InterestBacktestTests(unittest.TestCase):
    def test_three_point_forecast(self):
        self.assertEqual(
            three_point_linear_forecast([17010, 16804, 16147]),
            F(47372, 3),
        )

    def test_trend_loses_to_prior_quarter_carry(self):
        series = [10671, 13137, 12136, 12746, 12751, 13783,
                  14005, 14825, 16854, 17010, 16804, 16147]
        rows, maes = rolling_backtest(series)
        self.assertEqual(len(rows), 9)
        self.assertGreater(maes["three_point_trend"], maes["prior_quarter_carry"])
        self.assertGreater(maes["prior_year_same_quarter"], maes["prior_quarter_carry"])


if __name__ == "__main__":
    unittest.main()

from decimal import Decimal as D
import unittest

from earnings_advisor352_sequential_delta import (
    forecast,
    latest_delta_backtest,
    sequential_deltas,
)


class SequentialDeltaTests(unittest.TestCase):
    def test_lifevantage_gross_margin_delta_passes_narrow_gate(self):
        q1 = ["82.278", "80.797", "80.181", "79.898"]
        q2 = ["81.455", "78.090", "78.567", "80.527"]
        rows, mae = latest_delta_backtest(q1, q2)
        self.assertEqual(len(rows), 3)
        self.assertLess(mae["latest_delta"], mae["prior_q2_carry"])
        current = forecast("79.511", sequential_deltas(q1, q2))
        self.assertGreater(current, D("80.1"))
        self.assertLess(current, D("80.2"))


if __name__ == "__main__":
    unittest.main()

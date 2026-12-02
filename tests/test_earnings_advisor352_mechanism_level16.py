import unittest
from decimal import Decimal as D

from earnings_advisor352_mechanism_level16 import (
    frequency,
    ols_forecast,
    round_for_unit,
    unit_factor,
)


class Advisor352MechanismLevel16Tests(unittest.TestCase):
    def test_regular_cadence(self):
        self.assertEqual(frequency(["2024-12-31", "2025-03-31", "2025-06-30"])[0], "quarterly")
        self.assertEqual(frequency(["2022-12-31", "2023-12-31", "2024-12-31"])[0], "annual")
        self.assertIsNone(frequency(["2024-06-30", "2024-12-31", "2025-03-31"])[0])

    def test_unit_contract(self):
        self.assertEqual(unit_factor("thousand", "millions of USD"), D("0.001"))
        self.assertEqual(unit_factor("thousand", "USD thousands"), D(1))
        with self.assertRaises(ValueError):
            unit_factor("thousand", "basis points")

    def test_ols_and_rounding(self):
        forecast, slope = ols_forecast([D("60.229"), D("73.402"), D("70.159"), D("99.700")])
        self.assertEqual(forecast, D("104.6650"))
        self.assertEqual(slope, D("11.517"))
        self.assertEqual(round_for_unit(forecast, "USD millions"), D("104.7"))


if __name__ == "__main__":
    unittest.main()

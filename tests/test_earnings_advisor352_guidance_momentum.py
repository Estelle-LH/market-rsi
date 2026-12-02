import unittest
from decimal import Decimal as D

from earnings_advisor352_guidance_momentum import (
    guidance_momentum_forecast,
    mean_absolute_error,
    momentum_projection,
)


class GuidanceMomentumTests(unittest.TestCase):
    def test_current_take_two_forecast_rounds_to_1700(self):
        result = guidance_momentum_forecast(
            "1550", "1600", "1370", "1960.5", "1474.9", "10")
        self.assertEqual(result["rounded"], 1700)

    def test_historical_blend_beats_guidance_midpoint(self):
        guidance = ["825", "1435", "1325", "1375"]
        actual = ["866.1", "1380", "1340", "1370"]
        inputs = [
            ("814.3", "984.9", "957.5"),
            ("866.1", "1504.9", "984.9"),
            ("1380", "1444.9", "1504.9"),
            ("1340", "1474.9", "1444.9"),
        ]
        blended = [
            (g + momentum_projection(*row)) / 2
            for g, row in zip(map(D, guidance), inputs)
        ]
        self.assertLess(mean_absolute_error(blended, actual),
                        mean_absolute_error(guidance, actual))

    def test_invalid_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            guidance_momentum_forecast("2", "1", "1", "1", "1")
        with self.assertRaises(ValueError):
            momentum_projection("1", "1", "0")


if __name__ == "__main__":
    unittest.main()

import unittest
from decimal import Decimal as D

from earnings_advisor352_precision_rules import policy_value, round_multiple, round_significant


class Advisor352PrecisionRuleTests(unittest.TestCase):
    def test_significant_digit_rounding(self):
        self.assertEqual(round_significant("41087.145", 3), D("41100"))
        self.assertEqual(round_significant("0.012345", 3), D("0.0123"))
        self.assertEqual(round_significant("-8207.1", 2), D("-8200"))

    def test_kind_specific_policy(self):
        policy = {"amount_sig": 3, "percentage_places": 1, "bps_multiple": 25}
        self.assertEqual(policy_value("41087", "amount", policy), D("41100"))
        self.assertEqual(policy_value("12.34", "percentage", policy), D("12.3"))
        self.assertEqual(round_multiple("232", 25), D("225"))


if __name__ == "__main__":
    unittest.main()

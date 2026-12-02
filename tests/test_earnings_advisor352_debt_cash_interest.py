from decimal import Decimal as D
import unittest

from earnings_advisor352_debt_cash_interest import (
    forecast_net_cash_interest,
    quarterly_cash_interest,
    round_to_hundred,
)


class DebtCashInterestTests(unittest.TestCase):
    def setUp(self):
        self.debt = [
            ("70000", "3.85"),
            ("10000", "6.21"),
            ("3450", "5.28"),
            ("2500", "6.56"),
        ]

    def test_contractual_quarterly_interest(self):
        value = quarterly_cash_interest(self.debt)
        self.assertGreater(value, D("900"))
        self.assertLess(value, D("930"))

    def test_capitalized_interest_is_removed(self):
        value = forecast_net_cash_interest(
            self.debt, ["312", "303", "281", "303", "301"])
        self.assertGreater(value, D("600"))
        self.assertLess(value, D("625"))

    def test_conservative_reporting_precision(self):
        value = forecast_net_cash_interest(
            self.debt, ["312", "303", "281", "303", "301"],
            unused_commitment=("92500", ".25"))
        self.assertGreater(value, D("670"))
        self.assertLess(value, D("680"))
        self.assertEqual(round_to_hundred(value), D("700"))

    def test_rejects_negative_debt(self):
        with self.assertRaises(ValueError):
            quarterly_cash_interest([("-1", "3")])


if __name__ == "__main__":
    unittest.main()

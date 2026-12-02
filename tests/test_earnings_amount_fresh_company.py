from decimal import Decimal as D
import unittest

import earnings_amount_fresh_company as amount


class AmountFreshCompanyTests(unittest.TestCase):
    def test_prompt_is_bound_and_requires_amount_consistency(self):
        self.assertEqual(len(amount.PROMPT_SHA256), 64)
        self.assertIn("amount target", amount.FINAL)
        self.assertIn("cross-family median", amount.FINAL)
        self.assertIn("direct SEC observation", amount.FINAL)

    def test_family_context_uses_public_centers_and_robust_range(self):
        target = {"families": {
            "a": ["1", "3"], "b": ["5"], "c": ["7"], "d": ["9"]}}
        result = amount._centers(target)
        self.assertEqual(result["family_centers"], {"a": "2", "b": "5", "c": "7", "d": "9"})
        self.assertEqual(D(result["cross_family_median"]), D("6"))
        self.assertEqual(D(result["cross_family_min"]), D("2"))
        self.assertEqual(D(result["cross_family_max"]), D("9"))


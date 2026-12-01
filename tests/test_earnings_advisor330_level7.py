from decimal import Decimal
import unittest

from earnings_advisor330_level7 import (
    LEVEL7_SCHEMA,
    SELECTED_LEVEL6,
    _target_statistic,
    level7_specs,
    quantile,
)


class Advisor330Level7Tests(unittest.TestCase):
    def test_sixteen_specs_use_exact_selected_parents(self):
        rows = level7_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL6))

    def test_decimal_quantile_interpolates(self):
        self.assertEqual(quantile([0, 10], Decimal("0.25")), Decimal("2.50"))
        self.assertEqual(quantile([0, 10], Decimal("0.75")), Decimal("7.50"))

    def test_directional_quantile_reverses_for_negative_delta(self):
        positive, alpha = _target_statistic(
            "evidence_direction_quantile", "0.75", [0, 10], Decimal("1"))
        negative, _ = _target_statistic(
            "evidence_direction_quantile", "0.75", [0, 10], Decimal("-1"))
        self.assertEqual(positive, Decimal("7.50"))
        self.assertEqual(negative, Decimal("2.50"))
        self.assertEqual(alpha, Decimal("0.50"))

    def test_schema_is_distinct(self):
        self.assertEqual(LEVEL7_SCHEMA, "advisor330_discovery_level7_v1")


if __name__ == "__main__":
    unittest.main()

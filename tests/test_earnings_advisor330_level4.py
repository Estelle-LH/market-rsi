from decimal import Decimal
import unittest

from earnings_advisor330_level4 import (
    LEVEL4_SCHEMA,
    SELECTED_LEVEL3,
    _high_confidence,
    level4_specs,
)


class Advisor330Level4Tests(unittest.TestCase):
    def test_sixteen_specs_use_exact_selected_parents(self):
        rows = level4_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({row["node_id"] for row in rows}), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL3))

    def test_default_high_confidence_gate_is_conjunctive(self):
        spec = level4_specs()[0]
        self.assertTrue(_high_confidence(
            spec, True, Decimal("1.5"), Decimal("0.5"), 6, Decimal("2")))
        self.assertFalse(_high_confidence(
            spec, True, Decimal("1.49"), Decimal("0.5"), 6, Decimal("2")))
        self.assertFalse(_high_confidence(
            spec, True, Decimal("1.5"), Decimal("0.49"), 6, Decimal("2")))

    def test_vote_family_changes_only_vote_threshold(self):
        low = level4_specs()[8]
        high = level4_specs()[11]
        args = (True, Decimal("1.75"), Decimal("0.1"), 7, Decimal("3"))
        self.assertTrue(_high_confidence(low, *args))
        self.assertFalse(_high_confidence(high, *args))

    def test_schema_is_distinct(self):
        self.assertEqual(LEVEL4_SCHEMA, "advisor330_discovery_level4_v1")


if __name__ == "__main__":
    unittest.main()

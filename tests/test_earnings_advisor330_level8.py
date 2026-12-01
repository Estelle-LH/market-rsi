from decimal import Decimal
import unittest

from earnings_advisor330_level8 import (
    INCUMBENT_ID,
    LEVEL8_SCHEMA,
    MEMORY_PARENTS,
    apply_kind_scale,
    level8_specs,
)


class Advisor330Level8Tests(unittest.TestCase):
    def test_sixteen_specs_keep_champion_and_all_memory_parents(self):
        rows = level8_specs()
        self.assertEqual(len(rows), 16)
        self.assertTrue(all(row["prediction_parent_id"] == INCUMBENT_ID for row in rows))
        self.assertEqual({parent for row in rows for parent in row["memory_parent_ids"]},
                         set(MEMORY_PARENTS))

    def test_kind_scale_changes_only_named_kind(self):
        companies = {"A": {
            "X": {"kind": "amount"},
            "Y": {"kind": "percentage"},
        }}
        baseline = {"A": {"predictions": [
            {"target_id": "X", "predicted_value": "100"},
            {"target_id": "Y", "predicted_value": "10"},
        ]}}
        incumbent = {"A": {"predictions": [
            {"target_id": "X", "predicted_value": "110"},
            {"target_id": "Y", "predicted_value": "12"},
        ]}}
        result = apply_kind_scale(companies, baseline, incumbent, level8_specs()[1])
        values = {row["target_id"]: Decimal(row["predicted_value"])
                  for row in result["A"]["predictions"]}
        self.assertEqual(values["X"], Decimal("105"))
        self.assertEqual(values["Y"], Decimal("12"))

    def test_schema_is_distinct(self):
        self.assertEqual(LEVEL8_SCHEMA, "advisor330_discovery_level8_v1")


if __name__ == "__main__":
    unittest.main()

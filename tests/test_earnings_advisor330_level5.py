from decimal import Decimal
import unittest

from earnings_advisor330_level5 import (
    LEVEL5_SCHEMA,
    SELECTED_LEVEL4,
    apply_blend,
    level5_specs,
)


class Advisor330Level5Tests(unittest.TestCase):
    def fixture(self):
        companies = {"A": {"T": {"families": {
            "one": [110, 112], "two": [108], "three": [109]}}}}
        baseline = {"A": {"predictions": [{"target_id": "T", "predicted_value": "100"}]}}
        revisions = {"A": {"T": {
            "candidate_rows": [{"weight": "1", "previously_uncaptured": "1", "opened": True}],
            "fresh_point": "120", "shown_point": "100", "original_forecast": True,
        }}}
        parents = [{"A": {"predictions": [{"target_id": "T", "predicted_value": "105"}]}}]
        return companies, baseline, revisions, parents

    def test_sixteen_specs_use_exact_selected_parents(self):
        rows = level5_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL4))

    def test_agreement_blend_moves_toward_center(self):
        companies, baseline, revisions, parents = self.fixture()
        result = apply_blend(companies, baseline, revisions, parents, level5_specs()[0])
        value = Decimal(result["A"]["predictions"][0]["predicted_value"])
        self.assertGreater(value, Decimal("105"))
        self.assertLess(value, Decimal("110"))

    def test_disagreement_blend_does_not_fire_on_agreement(self):
        companies, baseline, revisions, parents = self.fixture()
        result = apply_blend(companies, baseline, revisions, parents, level5_specs()[4])
        value = Decimal(result["A"]["predictions"][0]["predicted_value"])
        self.assertEqual(value, Decimal("105"))

    def test_schema_is_distinct(self):
        self.assertEqual(LEVEL5_SCHEMA, "advisor330_discovery_level5_v1")


if __name__ == "__main__":
    unittest.main()

import unittest

from earnings_advisor330_level6 import LEVEL6_SCHEMA, SELECTED_LEVEL5, level6_specs


class Advisor330Level6Tests(unittest.TestCase):
    def test_sixteen_wide_specs_use_exact_selected_parents(self):
        rows = level6_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL5))
        self.assertEqual(len({(row["mechanism_family"], row["changed_value"])
                              for row in rows}), 16)

    def test_ranges_are_wider_than_level_five(self):
        rows = level6_specs()
        self.assertEqual(rows[0]["changed_value"], "0.30")
        self.assertEqual(rows[3]["changed_value"], "1.00")
        self.assertEqual(rows[8]["changed_value"], "0.80")
        self.assertEqual(LEVEL6_SCHEMA, "advisor330_discovery_level6_v1")


if __name__ == "__main__":
    unittest.main()

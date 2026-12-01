import unittest

from earnings_advisor330_level9 import LEVEL9_SCHEMA, MEMORY_PARENTS, level9_specs


class Advisor330Level9Tests(unittest.TestCase):
    def test_sixteen_specs_use_all_selected_memory_parents(self):
        rows = level9_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["memory_parent_ids"]},
                         set(MEMORY_PARENTS))

    def test_percentage_range_is_bounded_and_above_prior_level(self):
        rows = level9_specs()
        self.assertEqual([row["changed_value"] for row in rows[:4]],
                         ["2.50", "3.00", "4.00", "5.00"])
        self.assertEqual(LEVEL9_SCHEMA, "advisor330_discovery_level9_v1")


if __name__ == "__main__":
    unittest.main()

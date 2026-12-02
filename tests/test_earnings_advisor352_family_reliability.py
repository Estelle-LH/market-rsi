import unittest
from decimal import Decimal as D

from earnings_advisor352_family_reliability import family_stats, movement_stats, support_stats


class Advisor352FamilyReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"company_id": "A", "parent_value": "100", "candidate_value": "101",
             "delta_points": ".5", "source_families": ["x", "y"]},
            {"company_id": "B", "parent_value": "100", "candidate_value": "120",
             "delta_points": "-1", "source_families": ["x"]},
            {"company_id": "C", "parent_value": "100", "candidate_value": "100.5",
             "delta_points": "0", "source_families": ["y"]},
        ]

    def test_family_statistics_are_cross_company(self):
        rows = {row["family"]: row for row in family_stats(self.rows)}
        self.assertEqual(rows["x"]["companies"], 2)
        self.assertEqual(rows["x"]["mean_delta_points"], D("-.25"))
        self.assertEqual(rows["y"]["positive"], 1)

    def test_support_and_movement_buckets(self):
        support = {row["exact_family_support"]: row for row in support_stats(self.rows)}
        self.assertEqual(support[2]["positive"], 1)
        movement = movement_stats(self.rows)
        self.assertEqual(sum(row["observations"] for row in movement), 3)


if __name__ == "__main__":
    unittest.main()

import unittest

from earnings_advisor352_strict_mechanism import exact_observation


class Advisor352StrictMechanismTests(unittest.TestCase):
    def test_exact_observation_requires_unique_value(self):
        sweep = {"observations": [
            {"company_id": "A", "target_id": "T1", "candidate_value": "2",
             "parent_value": "1"},
            {"company_id": "A", "target_id": "T1", "candidate_value": "3",
             "parent_value": "1"},
        ]}
        self.assertEqual(exact_observation(sweep, "A", "T1", "2")["parent_value"], "1")
        with self.assertRaises(ValueError):
            exact_observation(sweep, "A", "T1", "4")


if __name__ == "__main__":
    unittest.main()

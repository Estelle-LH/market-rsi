import unittest

from earnings_advisor352_locked_candidate import SCHEMA


class LockedCandidateTests(unittest.TestCase):
    def test_schema_is_specific(self):
        self.assertEqual(SCHEMA, "advisor352_locked_single_target_v1")


if __name__ == "__main__":
    unittest.main()

import unittest

from tools.earnings_clean_trajectory_replay import same_number


class CleanTrajectoryReplayTests(unittest.TestCase):
    def test_numeric_format_does_not_change_score_match(self):
        self.assertTrue(same_number("3.70", "3.7"))
        self.assertTrue(same_number("95.0", 95))
        self.assertFalse(same_number("3.78", "3.8"))


if __name__ == "__main__":
    unittest.main()

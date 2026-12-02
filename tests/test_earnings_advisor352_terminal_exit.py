import unittest

from earnings_advisor352_terminal_exit import (
    REQUIRED_EVIDENCE,
    terminal_exit_forecast,
)


class TerminalExitTests(unittest.TestCase):
    def test_zero_requires_all_exit_evidence_and_exact_scope(self):
        self.assertEqual(terminal_exit_forecast(REQUIRED_EVIDENCE, True), 0)

    def test_partial_exit_does_not_trigger_zero(self):
        with self.assertRaises(ValueError):
            terminal_exit_forecast(REQUIRED_EVIDENCE - {"operating_assets_substantially_sold"}, True)

    def test_other_segment_does_not_inherit_exit(self):
        with self.assertRaises(ValueError):
            terminal_exit_forecast(REQUIRED_EVIDENCE, False)


if __name__ == "__main__":
    unittest.main()

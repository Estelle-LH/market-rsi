from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from earnings_target_mechanism_map import _state


class TargetMechanismMapTests(unittest.TestCase):
    def test_state_precedence(self):
        accepted = {"mechanism": "exact", "tier": "A", "marginal_points": "0.5"}
        self.assertEqual(_state(1, None, accepted), "accepted_local_mechanism")
        self.assertEqual(_state(1, None, None), "full_award_no_headroom")
        self.assertEqual(_state(.5, {"status": "tested_loss_revert"}, None),
                         "resolved_scored_no_advance")
        self.assertEqual(_state(0, {"status": "reject_historical_gate"}, None),
                         "resolved_prescore_rejection")
        self.assertEqual(_state(.5, {"status": "retain_latest_increment_rule"}, None),
                         "resolved_retain_parent")

    def test_unknown_state_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            _state(0, {"status": "mystery"}, None)


if __name__ == "__main__": unittest.main()

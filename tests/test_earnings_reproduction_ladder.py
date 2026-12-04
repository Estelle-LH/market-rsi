import json
import tempfile
import unittest
from pathlib import Path

from tools.earnings_reproduction_ladder import verify


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = REPO_ROOT / "research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-3.00-to-3.80.json"


class ReproductionLadderTests(unittest.TestCase):
    def test_checked_in_evidence_verifies_without_private_assets(self):
        result = verify(MANIFEST, REPO_ROOT, None, [])
        self.assertTrue(result["checked_in_evidence_ok"])
        self.assertTrue(result["evidence_replay_ready"])
        self.assertFalse(result["legacy_rounds_ok"])
        self.assertFalse(result["full_source_recompute_ready"])
        self.assertTrue(result["known_full_recompute_gaps"])

    def test_private_round_requires_exact_hash_score_and_decision(self):
        manifest = json.loads(MANIFEST.read_text())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = manifest["early_rounds"][0]
            path = root / "TRAIN25-CLEAN-ROUND1-FINAL-COMPARISON.json"
            path.write_text(json.dumps({"comparison": {"candidate_mean": 3.12, "decision": "ADOPT_CANDIDATE"}}))
            result = verify(MANIFEST, REPO_ROOT, root, [])
            self.assertEqual(result["legacy_rounds"][0]["actual_score"], 3.12)
            self.assertFalse(result["legacy_rounds"][0]["hash_matches"])
            self.assertFalse(result["legacy_rounds_ok"])


if __name__ == "__main__":
    unittest.main()

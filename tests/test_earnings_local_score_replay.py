import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from tools.earnings_local_score_replay import replay


class LocalScoreReplayTests(unittest.TestCase):
    def test_hash_and_score_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.json"
            candidate = root / "candidate.json"
            source.write_text("{}")
            candidate.write_text("{}")
            package = root / "package"
            bundle = root / "bundle"
            package.mkdir()
            bundle.mkdir()
            (package / "coauthor.py").write_text(
                "from decimal import Decimal\n"
                "def scores(bundle, candidate):\n"
                "    return {str(i): Decimal('1') for i in range(25)}\n"
            )

            digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "schema": "earnings_reproduction_local_assets_v1",
                "source_artifacts": [{"path": "source.json", "sha256": digest(source)}],
                "score_replay": [{
                    "id": "candidate",
                    "path": "candidate.json",
                    "sha256": digest(candidate),
                    "expected_points": "25",
                    "expected_mean": "1",
                }],
                "private_execution_inputs": {
                    "advisor_package": "package",
                    "scorer_bundle": "bundle",
                },
                "boundaries": {
                    "public_checkout_self_contained": False,
                    "stepwise_3_52_to_3_70_attributed": False,
                },
            }))
            sys.modules.pop("coauthor", None)
            result = replay(manifest, root)
            self.assertTrue(result["assets_ok"])
            self.assertTrue(result["scores_ok"])
            self.assertTrue(result["local_score_replay_ready"])


if __name__ == "__main__":
    unittest.main()

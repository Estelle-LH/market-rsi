from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_frontier16_dryrun as dryrun


class Frontier16DryRunTests(unittest.TestCase):
    def test_materializes_and_verifies_complete_level(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = dryrun.materialize(Path(temporary) / "level")
            self.assertTrue(result["valid"])
            self.assertTrue(result["synthetic_only"])
            self.assertEqual(result["children"], 16)
            self.assertEqual(result["temporary_challengers"], [])
            self.assertEqual(len(result["archived_children"]), 16)
            self.assertEqual(result["prediction_champion_id"], "dry-root-324")
            self.assertEqual(result["api_calls"], 0)
            self.assertEqual(result["cost_nano_usd"], 0)

    def test_manifest_cannot_claim_research(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "level"
            dryrun.materialize(output)
            manifest = json.loads((output / "manifest.json").read_text())
            manifest["research_claim"] = "improved"
            (output / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "synthetic-only"):
                dryrun.verify(output)

    def test_tampered_artifact_fails_content_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "level"
            dryrun.materialize(output)
            (output / "level" / "outcomes.json").write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "indexed file hash differs"):
                dryrun.verify(output)

    def test_refuses_to_mix_with_existing_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "level"
            output.mkdir()
            (output / "existing.txt").write_text("preserve me")
            with self.assertRaisesRegex(ValueError, "absent or empty"):
                dryrun.materialize(output)


if __name__ == "__main__":
    unittest.main()

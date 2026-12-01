from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_round18_local_bridge as bridge


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class LocalBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name).resolve()
        self.source = self.home / "historical-source"
        self.source.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.source, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=self.source, check=True)
        subprocess.run(["git", "config", "user.name", "Synthetic Test"], cwd=self.source, check=True)
        (self.source / "README.md").write_text("synthetic historical source\n")
        subprocess.run(["git", "add", "README.md"], cwd=self.source, check=True)
        subprocess.run(["git", "commit", "-qm", "fixture"], cwd=self.source, check=True)
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.source, check=True,
                                capture_output=True, text=True).stdout.strip()
        self.python = self.home / "python3.12"
        self.python.write_bytes(b"synthetic executable fixture\n")
        self.python.chmod(0o700)
        self.credential = self.home / "provider.env"
        self.credential.write_text("OPENAI_API_KEY=synthetic-test-value\n")
        self.credential.chmod(0o600)
        self.ledger = self.home / "ledger.sqlite3"
        with sqlite3.connect(self.ledger) as database:
            database.execute("CREATE TABLE config (key TEXT, value TEXT)")
            database.execute("CREATE TABLE requests (status TEXT)")
            database.execute("CREATE TABLE concurrent_request_owners (owner TEXT)")
        artifacts = []
        for index, name in enumerate(sorted(bridge.REQUIRED_ARTIFACTS)):
            path = self.home / "artifacts" / f"{index:02d}-{name}.json"
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps({"synthetic": True, "name": name}) + "\n")
            classification = "public" if name.startswith("public_") else "local_control"
            artifacts.append({"name": name, "path": str(path), "sha256": sha(path),
                              "classification": classification})
        self.manifest = self.home / "LOCAL_ARTIFACT_MANIFEST.json"
        self.manifest_value = {"schema": bridge.MANIFEST_SCHEMA,
            "source": {"path": str(self.source), "commit": commit},
            "python": {"path": str(self.python), "sha256": sha(self.python)},
            "credential": {"path": str(self.credential),
                           "required_key": "OPENAI_API_KEY", "required_mode": "0600"},
            "ledger": {"path": str(self.ledger)}, "artifacts": artifacts}
        self._write_manifest(self.manifest_value)
        self.output = self.home / "private-round18" / "ROUND18_LOCAL_BRIDGE.json"

    def _write_manifest(self, value):
        self.manifest.write_text(json.dumps(value))

    def test_create_and_verify_private_bridge(self):
        receipt = bridge.create_bridge(self.manifest, self.output)
        self.assertEqual(receipt["status"], "VERIFIED_IDLE")
        self.assertEqual(receipt["artifacts_bound"], len(bridge.REQUIRED_ARTIFACTS))
        self.assertFalse(receipt["paths_emitted"])
        self.assertFalse(receipt["heldout_opened"])
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)
        self.assertEqual(bridge.verify_bridge(self.output), receipt)

    def test_public_receipt_never_contains_paths_or_key(self):
        receipt = bridge.create_bridge(self.manifest, self.output)
        rendered = json.dumps(receipt)
        self.assertNotIn(str(self.home), rendered)
        self.assertNotIn("synthetic-test-value", rendered)

    def test_missing_required_artifact_fails_closed(self):
        bad = deepcopy(self.manifest_value)
        bad["artifacts"] = bad["artifacts"][1:]
        self._write_manifest(bad)
        with self.assertRaisesRegex(ValueError, "missing a required"):
            bridge.create_bridge(self.manifest, self.output)

    def test_pending_request_fails_closed(self):
        with sqlite3.connect(self.ledger) as database:
            database.execute("INSERT INTO requests(status) VALUES ('pending')")
        with self.assertRaisesRegex(ValueError, "pending requests"):
            bridge.create_bridge(self.manifest, self.output)

    def test_output_cannot_enter_historical_source(self):
        with self.assertRaisesRegex(ValueError, "outside the historical Source"):
            bridge.create_bridge(self.manifest, self.source / "bridge.json")

    def test_tampered_artifact_invalidates_existing_bridge(self):
        bridge.create_bridge(self.manifest, self.output)
        first = Path(self.manifest_value["artifacts"][0]["path"])
        first.write_text("tampered\n")
        with self.assertRaisesRegex(ValueError, "Artifact binding differs"):
            bridge.verify_bridge(self.output)


if __name__ == "__main__":
    unittest.main()

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_progress_log as progress


class ProgressLogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.log = self.root / "logs" / "events.jsonl"
        self.diary = self.root / "logs" / "RESEARCH-DIARY.md"

    @staticmethod
    def body(identifier="event-001"):
        return {
            "event_id": identifier,
            "experiment_id": "round18-16x3",
            "step": "Implement progress logging",
            "status": "PASS",
            "change_layers": ["execution_harness"],
            "author": "supervisor",
            "actual_parents": ["4afb5553ab6bf0169f93f04355897ff36319673e"],
            "observed_problem": "Research and engineering progress were recorded in fragmented schemas.",
            "proposed_change": "Add one append-only event contract and a generated plain-language diary.",
            "expected_benefit": "Every later action can be reconstructed and classified without exposing private reasoning.",
            "actual_result_or_uncertainty": "The logging contract passed its focused synthetic tests.",
            "what_persists": "The event schema, hash chain, verifier and diary renderer remain in Source.",
            "plain_language": {
                "what": "We added one durable log for observable research actions.",
                "why": "The previous receipts did not provide one readable research trajectory.",
                "observed": "The test event was appended, verified and rendered into a diary.",
                "next": "Use the log before implementing the 16-child policy.",
            },
            "evaluation_scope": "engineering",
            "prediction_decision": "not_evaluated",
            "development_decision": "adopt_capability",
            "attribution_status": "attributed",
            "attribution_evidence": [{"path": "tests/test_earnings_progress_log.py", "sha256": "a" * 64}],
            "actual_use": True,
            "measured_benefit": "A valid event is hash-chained and rendered deterministically.",
            "improvement_claims": ["execution_harness_improvement"],
            "evidence": [{"path": "tests/test_earnings_progress_log.py", "sha256": "a" * 64}],
            "cost_nano_usd": 0,
            "next_action": "Implement the 16-child frontier contract.",
        }

    def append(self, body=None, *, second=0):
        now = datetime(2026, 11, 30, 12, 0, second, tzinfo=timezone.utc)
        return progress.append_event(self.log, self.diary, body or self.body(), now=now)

    def test_append_verify_and_plain_diary(self):
        first = self.append()
        second = self.body("event-002")
        second.update(status="IN_PROGRESS", development_decision="test_promising_idea",
                      actual_use=False, measured_benefit=None, improvement_claims=[], evidence=[],
                      attribution_evidence=[], attribution_status="unconfirmed")
        second = self.append(second, second=1)
        events = progress.read_log(self.log)
        self.assertEqual([event["sequence"] for event in events], [1, 2])
        self.assertEqual(second["previous_event_sha256"], first["event_sha256"])
        text = self.diary.read_text()
        self.assertIn("Step 1: Implement progress logging", text)
        self.assertIn("What we did", text)
        self.assertNotIn("sk-", text)

    def test_tampered_hash_chain_is_rejected(self):
        self.append()
        value = json.loads(self.log.read_text().splitlines()[0])
        value["plain_language"]["observed"] = "Changed after sealing"
        self.log.write_text(json.dumps(value) + "\n")
        with self.assertRaisesRegex(ValueError, "hash differs"):
            progress.read_log(self.log)

    def test_secret_and_personal_path_are_rejected_before_write(self):
        for secret in ("OPENAI_API_KEY=not-a-real-value", "/Users/alice/private/file.json"):
            body = self.body()
            body["plain_language"]["what"] = secret
            with self.subTest(secret=secret), self.assertRaisesRegex(ValueError, "credential|personal"):
                self.append(body)
            self.assertFalse(self.log.exists())

    def test_memory_growth_cannot_claim_research_improvement_without_use(self):
        body = self.body()
        body.update(change_layers=["memory"], actual_use=False, measured_benefit=None,
                    improvement_claims=["research_process_improvement"])
        with self.assertRaisesRegex(ValueError, "later use"):
            self.append(body)

    def test_prediction_claims_require_matching_evaluation_scope(self):
        body = self.body()
        body.update(change_layers=["predictor_R"], evaluation_scope="discovery",
                    prediction_decision="confirmed_advance", development_decision="advance_prediction_branch",
                    actual_use=False, measured_benefit=None,
                    improvement_claims=["prediction_confirmed_improvement"])
        with self.assertRaisesRegex(ValueError, "untouched confirmation"):
            self.append(body)

    def test_variance_cannot_be_labelled_improvement(self):
        body = self.body()
        body.update(change_layers=["none"], attribution_status="variance",
                    prediction_decision="variance_only", development_decision="not_applicable",
                    actual_use=False, measured_benefit=None,
                    improvement_claims=["prediction_discovery_improvement"])
        with self.assertRaisesRegex(ValueError, "Variance"):
            self.append(body)

    def test_multi_layer_attribution_requires_ablation_evidence(self):
        body = self.body()
        body.update(change_layers=["execution_harness", "research_process"], attribution_evidence=[])
        with self.assertRaisesRegex(ValueError, "ablation"):
            self.append(body)

    def test_relative_evidence_paths_only(self):
        body = self.body()
        body["evidence"] = [{"path": "../outside.json", "sha256": "a" * 64}]
        with self.assertRaisesRegex(ValueError, "relative"):
            self.append(body)

    def test_incomplete_final_record_is_rejected(self):
        self.log.parent.mkdir(parents=True)
        self.log.write_text('{"schema":')
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            progress.read_log(self.log)


if __name__ == "__main__":
    unittest.main()

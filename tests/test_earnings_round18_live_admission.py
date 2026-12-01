from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_live_admission as admission
from test_earnings_evaluation_protocol import binding, plan_fixture


NOW = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)


def admission_fixture(plan):
    return {
        "schema": admission.SCHEMA,
        "experiment_id": plan["experiment_id"],
        "run_id": "round18-child00-discovery",
        "source": {"commit": plan["source_commit"], "manifest": binding("source-manifest", "1"),
                   "annotated_tag": "round18-child00-v1",
                   "tag_receipt": binding("tag-receipt", "2"),
                   "published_to_user_origin": True, "working_tree_clean": True},
        "candidate": plan["candidate"],
        "evaluation_plan": binding("evaluation-plan", "3"),
        "review": {"tests": binding("tests", "4"),
                   "independent_static_review": binding("static-review", "5"),
                   "synthetic_canary": binding("synthetic-canary", "6"),
                   "tests_passed": True, "review_passed": True, "canary_passed": True,
                   "reviewed_source_commit": plan["source_commit"]},
        "input": {"sealed_input": binding("sealed-input", "7"),
                  "token_count_receipt": binding("token-count", "8"),
                  "counted_tokens": 30_000, "max_input_tokens": 32_000,
                  "count_matches_sealed_input": True},
        "financial": {"ledger": binding("sole-ledger", "9"),
                      "activation_receipt": binding("activation", "a"),
                      "available_nano_usd": 1_000_000_000,
                      "reserved_nano_usd": 100_000_000, "pending_nano_usd": 0,
                      "shared_window_limit_nano_usd": 5_000_000_000,
                      "registration_repeated": False},
        "runtime": {"python_runtime": binding("python-runtime", "b"),
                    "dependency_lock": binding("dependency-lock", "c"),
                    "docker_image_digest": "sha256:" + "d" * 64,
                    "docker_identity_receipt": binding("docker-identity", "e"),
                    "docker_probe_seconds": 4.5, "provider": "openai",
                    "destination": admission.DESTINATION, "model": "gpt-6.1-sol"},
        "owner": {"owner_id": "round18-owner", "single_owner": True,
                  "max_company_concurrency": 8,
                  "serial_controller_author_review": True,
                  "one_request_per_company": True},
        "privacy": {"payload_manifest": binding("public-payload", "f"),
                    "public_source_qualified_only": True,
                    "destination": admission.DESTINATION,
                    "local_exclusions": sorted(admission.LOCAL_EXCLUSIONS),
                    "private_fields_logged": False},
        "clock": {"prepared_at_utc": "2026-12-01T12:00:00Z",
                  "planned_start_utc": "2026-12-01T12:15:00Z",
                  "latest_start_utc": "2026-12-01T12:30:00Z",
                  "owner_deadline_utc": "2026-12-01T14:00:00Z",
                  "closure_deadline_utc": "2026-12-01T14:10:00Z",
                  "owner_seconds": 5400, "closure_seconds": 600},
        "closure": {"operator": binding("closure-operator", "1"),
                    "fee_reconciliation": binding("fee-reconciliation", "2"),
                    "memory_reconciliation": binding("memory-reconciliation", "3"),
                    "terminal_states": list(admission.TERMINAL_STATES),
                    "append_only_history": True, "cleanup_receipt_required": True},
        "decision": "READY",
    }


class Round18LiveAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_fixture()
        self.manifest = admission_fixture(self.plan)

    def validate(self, manifest=None, now=NOW):
        return admission.validate(self.plan, manifest or self.manifest, now=now)

    def test_complete_manifest_is_ready(self):
        self.assertIs(self.validate(), self.manifest)

    def test_source_must_match_evaluation_source(self):
        bad = deepcopy(self.manifest)
        bad["source"]["commit"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "equal the frozen evaluation Source"):
            self.validate(bad)

    def test_candidate_cannot_change_at_admission(self):
        bad = deepcopy(self.manifest)
        bad["candidate"] = {"node_id": "other", "artifact": binding("other", "4")}
        with self.assertRaisesRegex(ValueError, "frozen evaluation candidate"):
            self.validate(bad)

    def test_unpublished_or_dirty_source_fails_closed(self):
        for field in ("published_to_user_origin", "working_tree_clean"):
            bad = deepcopy(self.manifest)
            bad["source"][field] = False
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "must be True"):
                self.validate(bad)

    def test_stale_review_or_failed_canary_fails_closed(self):
        bad = deepcopy(self.manifest)
        bad["review"]["reviewed_source_commit"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "exact Source commit"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["review"]["canary_passed"] = False
        with self.assertRaisesRegex(ValueError, "must be True"):
            self.validate(bad)

    def test_input_count_must_fit_and_match(self):
        bad = deepcopy(self.manifest)
        bad["input"]["counted_tokens"] = 32_001
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["input"]["count_matches_sealed_input"] = False
        with self.assertRaisesRegex(ValueError, "must be True"):
            self.validate(bad)

    def test_budget_registration_and_liability_are_preserved(self):
        bad = deepcopy(self.manifest)
        bad["financial"]["registration_repeated"] = True
        with self.assertRaisesRegex(ValueError, "must not be repeated"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["financial"]["reserved_nano_usd"] = 1_000_000_001
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.validate(bad)

    def test_runtime_identity_and_eight_second_probe_are_required(self):
        bad = deepcopy(self.manifest)
        bad["runtime"]["docker_probe_seconds"] = 8.1
        with self.assertRaisesRegex(ValueError, "within eight seconds"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["runtime"]["destination"] = "https://example.invalid"
        with self.assertRaisesRegex(ValueError, "Approved"):
            self.validate(bad)

    def test_single_owner_and_rolling_eight_are_required(self):
        bad = deepcopy(self.manifest)
        bad["owner"]["max_company_concurrency"] = 9
        with self.assertRaisesRegex(ValueError, "rolling-eight"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["owner"]["single_owner"] = False
        with self.assertRaisesRegex(ValueError, "must be True"):
            self.validate(bad)

    def test_all_private_categories_must_remain_local(self):
        bad = deepcopy(self.manifest)
        bad["privacy"]["local_exclusions"].remove("heldout")
        with self.assertRaisesRegex(ValueError, "remain local"):
            self.validate(bad)

    def test_full_owner_and_closure_clocks_must_fit(self):
        bad = deepcopy(self.manifest)
        bad["clock"]["owner_deadline_utc"] = "2026-12-01T13:59:59Z"
        with self.assertRaisesRegex(ValueError, "full owner clock"):
            self.validate(bad)
        bad = deepcopy(self.manifest)
        bad["clock"]["closure_deadline_utc"] = "2026-12-01T14:09:59Z"
        with self.assertRaisesRegex(ValueError, "full 600-second"):
            self.validate(bad)

    def test_expired_window_fails_closed(self):
        after = datetime(2026, 12, 1, 12, 30, 1, tzinfo=timezone.utc)
        with self.assertRaisesRegex(ValueError, "not currently within"):
            self.validate(now=after)

    def test_truthful_closure_contract_is_mandatory(self):
        bad = deepcopy(self.manifest)
        bad["closure"]["terminal_states"] = ["COMPLETE"]
        with self.assertRaisesRegex(ValueError, "truthful terminal"):
            self.validate(bad)


if __name__ == "__main__":
    unittest.main()

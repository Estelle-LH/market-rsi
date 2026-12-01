from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_evaluation_protocol as evaluation
import earnings_frontier16 as frontier


def binding(name, character="a"):
    return {"path": f"evaluation/{name}.json", "sha256": character * 64}


def plan_fixture():
    companies = [{"company_id": f"company-{index:02d}",
                  "target_ids": [f"company-{index:02d}-target-{target}" for target in range(5)]}
                 for index in range(25)]
    return {
        "schema": evaluation.PLAN_SCHEMA,
        "experiment_id": "round18-evaluation",
        "source_commit": "1" * 40,
        "candidate": {"node_id": "candidate-new", "artifact": binding("candidate", "1")},
        "actual_parent": {"node_id": "parent-324", "artifact": binding("parent", "2")},
        "prediction_reference": {"node_id": "parent-324", "score": 3.24,
                                 "evidence": [binding("reference", "3")]},
        "discovery_panel": {"manifest": binding("discovery-panel", "4"),
                            "companies": companies},
        "confirmation_panel_commitment": binding("sealed-confirmation", "5"),
        "metric": {"schema": "company_equal_fractional_award_v1",
                   "targets_per_company": 5, "score_min": 0, "score_max": 5},
        "exposure_policy": {"discovery": "reused_training",
            "confirmation": "sealed_until_single_candidate_frozen",
            "confirmation_contents_available_to_researcher": False},
    }


def discovery_fixture(plan):
    rows = []
    for company in plan["discovery_panel"]["companies"]:
        targets = []
        for target_id, award in zip(company["target_ids"], [1, 1, 1, 0.25, 0]):
            targets.append({"target_id": target_id, "status": "SCORED", "award": award,
                            "evidence": [binding("target-" + target_id, "6")]})
        rows.append({"company_id": company["company_id"], "target_results": targets,
                     "company_score": 3.25,
                     "evidence": [binding("company-" + company["company_id"], "7")]})
    return {
        "schema": evaluation.DISCOVERY_SCHEMA,
        "experiment_id": plan["experiment_id"],
        "plan_sha256": frontier.digest(plan),
        "candidate": plan["candidate"],
        "evaluation_scope": "discovery",
        "status": "COMPLETE",
        "company_results": rows,
        "coverage": {"companies_reported": 25, "companies_complete": 25,
                     "targets_scored": 125, "companies_expected": 25, "targets_expected": 125},
        "company_equal_score": 3.25,
        "prediction_decision": "discovery_advance",
        "development_decision": "advance_prediction_branch",
        "cost_nano_usd": 0,
        "closure": binding("discovery-closure", "8"),
    }


def request_fixture(plan):
    return {"schema": evaluation.CONFIRMATION_REQUEST_SCHEMA,
            "experiment_id": plan["experiment_id"], "plan_sha256": frontier.digest(plan),
            "discovery_result": binding("discovery-result", "9"),
            "frozen_candidate": plan["candidate"],
            "confirmation_panel_commitment": plan["confirmation_panel_commitment"],
            "mutation_locked": True}


def confirmation_fixture(plan, request):
    return {"schema": evaluation.CONFIRMATION_RESULT_SCHEMA,
            "experiment_id": plan["experiment_id"],
            "request_sha256": frontier.digest(request), "candidate": plan["candidate"],
            "evaluation_scope": "confirmation", "status": "COMPLETE",
            "aggregate_score": 3.26, "prediction_decision": "confirmed_advance",
            "evidence": [binding("confirmation-result", "a")],
            "closure": binding("confirmation-closure", "b"), "cost_nano_usd": 0}


class EvaluationProtocolTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_fixture()
        self.discovery = discovery_fixture(self.plan)
        self.request = request_fixture(self.plan)

    def test_plan_freezes_25_companies_and_125_targets(self):
        self.assertIs(evaluation.validate_plan(self.plan), self.plan)
        bad = deepcopy(self.plan)
        bad["discovery_panel"]["companies"].pop()
        with self.assertRaisesRegex(ValueError, "exactly 25"):
            evaluation.validate_plan(bad)

    def test_plan_rejects_reused_target_identity(self):
        bad = deepcopy(self.plan)
        bad["discovery_panel"]["companies"][1]["target_ids"][0] = (
            bad["discovery_panel"]["companies"][0]["target_ids"][0])
        with self.assertRaisesRegex(ValueError, "globally distinct"):
            evaluation.validate_plan(bad)

    def test_complete_discovery_uses_company_equal_score(self):
        self.assertIs(evaluation.validate_discovery(self.plan, self.discovery), self.discovery)

    def test_unscored_target_cannot_receive_invented_zero(self):
        bad = deepcopy(self.discovery)
        target = bad["company_results"][0]["target_results"][0]
        target.update(status="EXECUTION_FAILURE", award=0)
        with self.assertRaisesRegex(ValueError, "invented award"):
            evaluation.validate_discovery(self.plan, bad)

    def test_partial_discovery_cannot_claim_full_score(self):
        partial = deepcopy(self.discovery)
        partial["status"] = "PARTIAL"
        partial["company_results"].pop()
        partial["coverage"].update(companies_reported=24, companies_complete=24,
                                   targets_scored=120)
        with self.assertRaisesRegex(ValueError, "Partial Discovery"):
            evaluation.validate_discovery(self.plan, partial)
        partial["company_equal_score"] = None
        partial["prediction_decision"] = "inconclusive"
        self.assertIs(evaluation.validate_discovery(self.plan, partial), partial)

    def test_discovery_advance_is_only_provisional(self):
        bad = deepcopy(self.discovery)
        bad["prediction_decision"] = "confirmed_advance"
        with self.assertRaisesRegex(ValueError, "Discovery prediction decision"):
            evaluation.validate_discovery(self.plan, bad)

    def test_confirmation_requires_complete_discovery(self):
        partial = deepcopy(self.discovery)
        partial["status"] = "PARTIAL"
        partial["company_results"].pop()
        partial["coverage"].update(companies_reported=24, companies_complete=24,
                                   targets_scored=120)
        partial["company_equal_score"] = None
        partial["prediction_decision"] = "inconclusive"
        with self.assertRaisesRegex(ValueError, "complete Discovery"):
            evaluation.validate_confirmation_request(self.plan, partial, self.request)

    def test_confirmation_candidate_cannot_mutate(self):
        bad = deepcopy(self.request)
        bad["frozen_candidate"] = {"node_id": "other", "artifact": binding("other", "c")}
        with self.assertRaisesRegex(ValueError, "exact Discovery candidate"):
            evaluation.validate_confirmation_request(self.plan, self.discovery, bad)

    def test_confirmation_decision_uses_same_reference(self):
        result = confirmation_fixture(self.plan, self.request)
        self.assertIs(evaluation.validate_confirmation(self.plan, self.discovery,
                                                       self.request, result), result)
        result["prediction_decision"] = "retain_parent"
        with self.assertRaisesRegex(ValueError, "frozen comparator"):
            evaluation.validate_confirmation(self.plan, self.discovery, self.request, result)

    def test_incomplete_confirmation_cannot_claim_gain(self):
        result = confirmation_fixture(self.plan, self.request)
        result.update(status="INCOMPLETE", aggregate_score=3.26,
                      prediction_decision="confirmed_advance")
        with self.assertRaisesRegex(ValueError, "Incomplete confirmation"):
            evaluation.validate_confirmation(self.plan, self.discovery, self.request, result)
        result.update(aggregate_score=None, prediction_decision="inconclusive")
        self.assertIs(evaluation.validate_confirmation(self.plan, self.discovery,
                                                       self.request, result), result)


if __name__ == "__main__":
    unittest.main()

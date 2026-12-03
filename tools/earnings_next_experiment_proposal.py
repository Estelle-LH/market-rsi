"""Validate the prospective post-3.80 fresh-evidence experiment proposal."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import earnings_frontier16 as frontier


SCHEMA = "round18_next_experiment_proposal_v2"
EXPECTED_SOURCE_PARENT_COMMIT = "ab3db7c8e2198a4c6fa04e188f53bb575da595a9"
EXPECTED_MEMORY_HEAD = {
    "path": "research/market_rsi/experiments/round18_16x3/logs/events.jsonl",
    "sha256": "f2a9b8f9bd5d9eaddc5aed59a1643db1462a6f6dab1fb57ce80fda842e8c2928",
}
EXPECTED_PARENT = {
    "id": "advisor352-full-discovery@3.80",
    "discovery_score": 3.8,
    "candidate_sha256": "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286",
    "evaluation_scope": "reused_25_company_125_target_development_panel",
    "confirmation_status": "not_independently_confirmed",
}
REQUIRED_STAGES = [
    "plan literal searches without target answers or reward",
    "select and open allowed public filing passages",
    "produce five company-level forecasts from the frozen 3.80 champion",
    "seal every company candidate and public audit before scoring",
    "score the complete development panel once",
    "admit zero to sixteen attributable children from frozen evidence",
    "promote one strict winner or retain the champion and archive resolved children",
]
FIELDS = {
    "schema", "proposal_id", "status", "evaluation_scope", "source_parent_commit",
    "active_prediction_parent", "memory_head", "hypothesis", "mechanism_change",
    "support_observation", "refute_observation", "research_design", "selection_policy",
    "controls", "success_criterion", "failure_learning", "claim_limit",
}


def _exact_text(value, label):
    frontier._text(value, label)


def validate(value):
    if not isinstance(value, dict) or set(value) != FIELDS or value["schema"] != SCHEMA:
        raise ValueError("Exact prospective next-experiment proposal required")
    frontier._identifier(value["proposal_id"], "proposal ID")
    if value["status"] != "FROZEN_BEFORE_LIVE_RESULTS":
        raise ValueError("Proposal must be frozen before live results")
    if value["evaluation_scope"] != "original_25_company_125_target_discovery":
        raise ValueError("Only the original development panel is allowed")
    if value["source_parent_commit"] != EXPECTED_SOURCE_PARENT_COMMIT:
        raise ValueError("Exact parent Source commit required")
    if value["active_prediction_parent"] != EXPECTED_PARENT:
        raise ValueError("Proposal must start from the exact 3.80 canonical champion")
    frontier._binding(value["memory_head"], "memory head")
    if value["memory_head"] != EXPECTED_MEMORY_HEAD:
        raise ValueError("Exact pre-proposal memory head required")
    for label in ("hypothesis", "mechanism_change", "support_observation",
                  "refute_observation", "success_criterion", "failure_learning", "claim_limit"):
        _exact_text(value[label], label)
    design = value["research_design"]
    design_fields = {"model", "reasoning_effort", "companies", "targets",
                     "logical_calls_per_company", "expected_logical_calls", "stages"}
    if (not isinstance(design, dict) or set(design) != design_fields
            or design["model"] != "gpt-6.1-sol" or design["reasoning_effort"] != "max"
            or design["companies"] != 25 or design["targets"] != 125
            or design["logical_calls_per_company"] != 3
            or design["expected_logical_calls"] != 75
            or design["stages"] != REQUIRED_STAGES):
        raise ValueError("Exact fresh-evidence research design required")
    policy = value["selection_policy"]
    if (not isinstance(policy, dict)
            or policy.get("rule") != frontier.CANONICAL_SELECTION_RULE
            or policy.get("child_capacity") != {"minimum": 0, "maximum": 16}
            or policy.get("one_active_prediction_champion") is not True
            or policy.get("temporary_challengers_maximum") != 2
            or set(policy) != {"rule", "child_capacity", "one_active_prediction_champion",
                               "temporary_challengers_maximum"}):
        raise ValueError("Canonical champion/challenger selection policy required")
    controls = value["controls"]
    required_controls = {
        "reward_or_target_answer_available_during_proposal": False,
        "same_development_rows_for_parent_and_candidates": True,
        "heldout_remains_sealed": True,
        "single_existing_ledger": True,
        "fresh_fixed_owner_windows_required": True,
        "shared_window_limit_usd": "5",
        "no_replay_of_completed_company": True,
        "no_child_before_fresh_evidence_is_frozen": True,
    }
    if controls != required_controls:
        raise ValueError("Exact no-reward privacy and accounting controls required")
    if value["claim_limit"] != "Discovery only; no confirmation or generalization claim.":
        raise ValueError("Discovery-only claim limit required")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True)
    args = parser.parse_args(argv)
    value = json.loads(Path(args.proposal).read_text())
    validate(value)
    print(json.dumps({"valid": True, "proposal_id": value["proposal_id"],
                      "active_prediction_parent": EXPECTED_PARENT["id"],
                      "prediction_claim": "none", "api_calls": 0,
                      "cost_nano_usd": 0}, sort_keys=True))


if __name__ == "__main__":
    main()

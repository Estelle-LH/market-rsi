"""Validate the frozen bounded direct-candidate selection proposal."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import earnings_bounded_direct_company as profile
import earnings_frontier16 as frontier


SCHEMA = "round18_bounded_direct_selection_proposal_v1"
EXPECTED_SOURCE_PARENT_COMMIT = "7519f86b562752442cd7a46e3e436e56024c3bc2"
EXPECTED_MEMORY_HEAD = {
    "path": "research/market_rsi/experiments/round18_16x3/logs/events.jsonl",
    "sha256": "3a1186888ef2c0f83502954986e4906d1c2e14f00b5b6b3b3359ec1610ec48f4",
}
EXPECTED_PARENT = {
    "id": "advisor352-full-discovery@3.80", "discovery_score": 3.8,
    "candidate_sha256": "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286",
    "evaluation_scope": "reused_25_company_125_target_development_panel",
    "confirmation_status": "not_independently_confirmed",
}
EXPECTED_PROFILE = {"name": profile.PROFILE, "prompt_sha256": profile.PROMPT_SHA256}
STAGES = [
    "plan literal searches without target answers or reward",
    "select and open allowed public filing passages",
    "build at most eight same-year same-metric same-unit direct candidates per target",
    "select only parent or one bounded candidate",
    "construct and verify the direct public proof deterministically",
    "seal every company candidate and public audit before scoring",
    "score the complete development panel once",
    "promote one strict winner or retain the champion and archive resolved children",
]
FIELDS = {"schema", "proposal_id", "status", "evaluation_scope", "source_parent_commit",
          "active_prediction_parent", "memory_head", "research_profile", "hypothesis",
          "mechanism_change", "support_observation", "refute_observation", "research_design",
          "selection_policy", "controls", "success_criterion", "failure_learning", "claim_limit"}


def validate(value):
    if not isinstance(value, dict) or set(value) != FIELDS or value["schema"] != SCHEMA:
        raise ValueError("Exact bounded-direct proposal required")
    frontier._identifier(value["proposal_id"], "proposal ID")
    if value["proposal_id"] != "round18-level32-bounded-direct-selection":
        raise ValueError("Exact bounded-direct proposal ID required")
    if value["status"] != "FROZEN_BEFORE_LIVE_RESULTS":
        raise ValueError("Proposal must be frozen before live results")
    if value["evaluation_scope"] != "original_25_company_125_target_discovery":
        raise ValueError("Only the original Discovery panel is allowed")
    if value["source_parent_commit"] != EXPECTED_SOURCE_PARENT_COMMIT:
        raise ValueError("Exact pre-proposal Source commit required")
    if value["active_prediction_parent"] != EXPECTED_PARENT:
        raise ValueError("Exact 3.80 parent required")
    frontier._binding(value["memory_head"], "memory head")
    if value["memory_head"] != EXPECTED_MEMORY_HEAD:
        raise ValueError("Exact pre-proposal memory head required")
    if value["research_profile"] != EXPECTED_PROFILE:
        raise ValueError("Exact bounded-direct prompt required")
    for label in ("hypothesis", "mechanism_change", "support_observation",
                  "refute_observation", "success_criterion", "failure_learning", "claim_limit"):
        frontier._text(value[label], label)
    expected_design = {"model": "gpt-6.1-sol", "reasoning_effort": "max", "companies": 25,
                       "targets": 125, "logical_calls_per_company": 3,
                       "expected_logical_calls": 75, "stages": STAGES}
    if value["research_design"] != expected_design:
        raise ValueError("Exact bounded-direct research design required")
    policy = value["selection_policy"]
    if (not isinstance(policy, dict) or policy.get("rule") != frontier.CANONICAL_SELECTION_RULE
            or policy.get("child_capacity") != {"minimum": 0, "maximum": 16}
            or policy.get("one_active_prediction_champion") is not True
            or policy.get("temporary_challengers_maximum") != 2
            or set(policy) != {"rule", "child_capacity", "one_active_prediction_champion",
                               "temporary_challengers_maximum"}):
        raise ValueError("Canonical selection policy required")
    expected_controls = {
        "reward_or_target_answer_available_during_proposal": False,
        "same_development_rows_for_parent_and_candidates": True,
        "heldout_remains_sealed": True, "single_existing_ledger": True,
        "fresh_fixed_owner_windows_required": True, "shared_window_limit_usd": "5",
        "no_replay_of_completed_company": True, "no_prompt_change_after_first_count": True,
        "model_cannot_write_free_numeric_value": True,
        "unverified_revision_falls_back_to_exact_parent": True,
        "candidate_limit_per_target": 8,
    }
    if value["controls"] != expected_controls:
        raise ValueError("Exact bounded-direct controls required")
    if value["claim_limit"] != "Discovery only; no confirmation or generalization claim.":
        raise ValueError("Discovery-only claim required")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True)
    args = parser.parse_args(argv)
    value = validate(json.loads(Path(args.proposal).read_text()))
    print(json.dumps({"valid": True, "proposal_id": value["proposal_id"],
                      "profile": value["research_profile"]["name"],
                      "api_calls": 0, "cost_nano_usd": 0}, sort_keys=True))


if __name__ == "__main__":
    main()

"""Evaluate an advisor352 mechanism without current-target answer or reward.

The gate is deliberately narrow: it decides whether a single mechanism may
produce one frozen candidate for an unseen company.  It does not score,
optimize, retry, or inspect evaluation answers.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


POLICY_SCHEMA = "advisor352_zero_reward_transfer_policy_v1"
CANDIDATE_SCHEMA = "advisor352_zero_reward_transfer_candidate_v1"
RESULT_SCHEMA = "advisor352_zero_reward_transfer_result_v1"

POLICY_FIELDS = {
    "schema", "policy_id", "common_requirements", "mechanisms", "decisions",
    "evaluation_boundary",
}
CANDIDATE_FIELDS = {
    "schema", "company_id", "target_id", "mechanism", "parameter_source",
    "semantic_contract", "current_target_answer_seen",
    "current_target_reward_seen", "mechanism_checks", "rolling_history",
}
SEMANTIC_FIELDS = {"metric_match", "entity_match", "unit_match", "horizon_match"}
HISTORY_FIELDS = {"trials", "wins", "candidate_mae", "baseline_mae"}


def _decimal(value, label):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{label} must be a finite decimal or null") from None
    if not number.is_finite():
        raise ValueError(f"{label} must be a finite decimal or null")
    return number


def validate_policy(policy):
    if not isinstance(policy, dict) or set(policy) != POLICY_FIELDS:
        raise ValueError("Exact policy fields required")
    if policy["schema"] != POLICY_SCHEMA:
        raise ValueError("Unknown policy schema")
    if not isinstance(policy["policy_id"], str) or not policy["policy_id"]:
        raise ValueError("Nonempty policy_id required")
    common = policy["common_requirements"]
    expected_common = {
        "metric_match", "entity_match", "unit_match", "horizon_match",
        "current_target_answer_seen", "current_target_reward_seen",
        "allowed_parameter_sources",
    }
    if not isinstance(common, dict) or set(common) != expected_common:
        raise ValueError("Exact common requirements required")
    for field in ("metric_match", "entity_match", "unit_match", "horizon_match"):
        if common[field] is not True:
            raise ValueError("Semantic requirements must fail closed")
    for field in ("current_target_answer_seen", "current_target_reward_seen"):
        if common[field] is not False:
            raise ValueError("Target answer and reward must remain unseen")
    sources = common["allowed_parameter_sources"]
    if not isinstance(sources, list) or not sources or len(sources) != len(set(sources)):
        raise ValueError("Distinct allowed parameter sources required")
    mechanisms = policy["mechanisms"]
    expected_mechanisms = {
        "exact_period_identity", "complete_component_arithmetic",
        "latest_increment_cumulative_bridge", "same_definition_seasonal_ratio",
    }
    if not isinstance(mechanisms, dict) or set(mechanisms) != expected_mechanisms:
        raise ValueError("Exact mechanism policy required")
    if policy["decisions"] != ["ELIGIBLE_ZERO_REWARD", "ABSTAIN"]:
        raise ValueError("Exact fail-closed decisions required")
    if not isinstance(policy["evaluation_boundary"], str) or not policy["evaluation_boundary"]:
        raise ValueError("Evaluation boundary required")
    return policy


def validate_candidate(candidate, policy):
    if not isinstance(candidate, dict) or set(candidate) != CANDIDATE_FIELDS:
        raise ValueError("Exact candidate fields required")
    if candidate["schema"] != CANDIDATE_SCHEMA:
        raise ValueError("Unknown candidate schema")
    for field in ("company_id", "target_id"):
        if not isinstance(candidate[field], str) or not candidate[field]:
            raise ValueError(f"Nonempty {field} required")
    if candidate["mechanism"] not in policy["mechanisms"]:
        raise ValueError("Unknown mechanism")
    if candidate["parameter_source"] not in policy["common_requirements"]["allowed_parameter_sources"]:
        raise ValueError("Unapproved parameter source")
    semantics = candidate["semantic_contract"]
    if not isinstance(semantics, dict) or set(semantics) != SEMANTIC_FIELDS:
        raise ValueError("Exact semantic contract required")
    if any(type(semantics[field]) is not bool for field in SEMANTIC_FIELDS):
        raise ValueError("Semantic checks must be booleans")
    for field in ("current_target_answer_seen", "current_target_reward_seen"):
        if type(candidate[field]) is not bool:
            raise ValueError("Answer and reward visibility must be boolean")
    checks = candidate["mechanism_checks"]
    if not isinstance(checks, dict) or any(type(value) is not bool for value in checks.values()):
        raise ValueError("Mechanism checks must be a boolean object")
    history = candidate["rolling_history"]
    if not isinstance(history, dict) or set(history) != HISTORY_FIELDS:
        raise ValueError("Exact rolling history required")
    if type(history["trials"]) is not int or type(history["wins"]) is not int:
        raise ValueError("Rolling counts must be integers")
    if history["trials"] < 0 or history["wins"] < 0 or history["wins"] > history["trials"]:
        raise ValueError("Invalid rolling counts")
    for field in ("candidate_mae", "baseline_mae"):
        if history[field] is not None:
            _decimal(history[field], field)
    return candidate


def evaluate(policy, candidate):
    validate_policy(policy)
    validate_candidate(candidate, policy)
    reasons = []
    semantics = candidate["semantic_contract"]
    for field in sorted(SEMANTIC_FIELDS):
        if not semantics[field]:
            reasons.append(f"semantic_contract_failed:{field}")
    if candidate["current_target_answer_seen"]:
        reasons.append("current_target_answer_seen")
    if candidate["current_target_reward_seen"]:
        reasons.append("current_target_reward_seen")

    mechanism = candidate["mechanism"]
    checks = candidate["mechanism_checks"]
    history = candidate["rolling_history"]
    rule = policy["mechanisms"][mechanism]
    if mechanism == "exact_period_identity":
        if checks.get(rule["required_check"]) is not True:
            reasons.append("periods_do_not_tile_exactly")
    elif mechanism == "complete_component_arithmetic":
        for check in rule["required_checks"]:
            if checks.get(check) is not True:
                reasons.append(f"mechanism_check_failed:{check}")
    else:
        minimum = rule["minimum_rolling_trials"]
        if history["trials"] < minimum:
            reasons.append(f"insufficient_rolling_trials:{history['trials']}<{minimum}")
        if rule["require_majority_wins"] and history["wins"] * 2 <= history["trials"]:
            reasons.append("rolling_wins_not_majority")
        if rule["require_candidate_mae_below_baseline"]:
            if history["candidate_mae"] is None or history["baseline_mae"] is None:
                reasons.append("rolling_mae_missing")
            elif _decimal(history["candidate_mae"], "candidate_mae") >= _decimal(
                    history["baseline_mae"], "baseline_mae"):
                reasons.append("candidate_mae_not_below_baseline")

    decision = "ABSTAIN" if reasons else "ELIGIBLE_ZERO_REWARD"
    return {
        "schema": RESULT_SCHEMA,
        "policy_id": policy["policy_id"],
        "company_id": candidate["company_id"],
        "target_id": candidate["target_id"],
        "mechanism": mechanism,
        "decision": decision,
        "reasons": reasons,
        "current_target_answer_seen": candidate["current_target_answer_seen"],
        "current_target_reward_seen": candidate["current_target_reward_seen"],
        "confirmation_claim": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--candidate", required=True)
    args = parser.parse_args(argv)
    policy = json.loads(Path(args.policy).read_text())
    candidate = json.loads(Path(args.candidate).read_text())
    print(json.dumps(evaluate(policy, candidate), sort_keys=True))


if __name__ == "__main__":
    main()

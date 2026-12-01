"""Validate prospective earnings evolution proposals against learned rules."""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re


POLICY_SCHEMA = "earnings_advisor_lessons_policy_v1"
PROPOSAL_SCHEMA = "earnings_evolution_proposal_v1"
POLICY_FIELDS = {"schema", "effective_after_level", "rules", "lessons"}
RULE_FIELDS = {
    "required_child_count", "plateau_trigger_nonadvancing_levels",
    "minimum_mechanism_families_after_plateau",
    "maximum_children_per_mechanism_family_after_plateau",
    "maximum_parameter_only_children_after_plateau",
    "minimum_information_children_after_plateau",
    "quantity_positive_gate_allowed", "reused_panel_max_claim",
    "predictor_gain_comparisons", "confirmation_requires_independent_panel",
}
PROPOSAL_FIELDS = {
    "schema", "proposal_id", "prior_nonadvancing_levels", "panel_status",
    "requested_claim", "score_comparison", "children",
}
COMPARISON_FIELDS = {"kind", "parent_score", "candidate_score", "attributed_to"}
CHILD_FIELDS = {
    "node_id", "mechanism_family", "changed_stage", "research_question",
    "parameter_only", "evidence_quality_basis", "role",
}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
STAGES = {
    "information_acquisition", "evidence_selection", "prediction_rule",
    "memory_policy", "execution_harness",
}
QUALITY = {"relevance", "novelty", "temporal_match", "consistency", "quantity", "none"}
ROLES = {"candidate", "negative_control"}
CLAIMS = {"none", "discovery_improvement", "confirmed_improvement"}
PANELS = {"reused", "independent"}
COMPARISONS = {"none", "historical_vs_rerun", "paired_ab", "independent_confirmation"}
ATTRIBUTIONS = {"none", "run_variance", "predictor"}


def _integer(value, label, *, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")


def _text(value, label, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Bounded nonblank {label} required")


def _score(value, label):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Finite {label} required") from None
    if not number.is_finite():
        raise ValueError(f"Finite {label} required")
    return number


def validate_policy(value):
    if not isinstance(value, dict) or set(value) != POLICY_FIELDS:
        raise ValueError("Exact policy fields required")
    if value["schema"] != POLICY_SCHEMA:
        raise ValueError("Unknown policy schema")
    _integer(value["effective_after_level"], "effective_after_level", minimum=1)
    rules = value["rules"]
    if not isinstance(rules, dict) or set(rules) != RULE_FIELDS:
        raise ValueError("Exact policy rule fields required")
    for label in (
        "required_child_count", "plateau_trigger_nonadvancing_levels",
        "minimum_mechanism_families_after_plateau",
        "maximum_children_per_mechanism_family_after_plateau",
        "maximum_parameter_only_children_after_plateau",
        "minimum_information_children_after_plateau",
    ):
        _integer(rules[label], label, minimum=1 if label != "maximum_parameter_only_children_after_plateau" else 0)
    if rules["required_child_count"] != 16:
        raise ValueError("Current frontier policy requires exactly sixteen children")
    if type(rules["quantity_positive_gate_allowed"]) is not bool:
        raise ValueError("quantity_positive_gate_allowed must be boolean")
    if type(rules["confirmation_requires_independent_panel"]) is not bool:
        raise ValueError("confirmation_requires_independent_panel must be boolean")
    if rules["reused_panel_max_claim"] != "discovery_improvement":
        raise ValueError("Reused panels may support Discovery only")
    comparisons = rules["predictor_gain_comparisons"]
    if comparisons != ["paired_ab", "independent_confirmation"]:
        raise ValueError("Predictor gain requires paired or independent comparison")
    lessons = value["lessons"]
    if not isinstance(lessons, list) or len(lessons) < 5:
        raise ValueError("At least five learned rules required")
    for index, lesson in enumerate(lessons):
        _text(lesson, f"lessons[{index}]")
    return value


def validate_proposal(value, policy):
    validate_policy(policy)
    if not isinstance(value, dict) or set(value) != PROPOSAL_FIELDS:
        raise ValueError("Exact proposal fields required")
    if value["schema"] != PROPOSAL_SCHEMA:
        raise ValueError("Unknown proposal schema")
    if not isinstance(value["proposal_id"], str) or IDENTIFIER.fullmatch(value["proposal_id"]) is None:
        raise ValueError("Bounded proposal ID required")
    _integer(value["prior_nonadvancing_levels"], "prior_nonadvancing_levels")
    if value["panel_status"] not in PANELS or value["requested_claim"] not in CLAIMS:
        raise ValueError("Known panel status and requested claim required")

    comparison = value["score_comparison"]
    if not isinstance(comparison, dict) or set(comparison) != COMPARISON_FIELDS:
        raise ValueError("Exact score-comparison fields required")
    if comparison["kind"] not in COMPARISONS or comparison["attributed_to"] not in ATTRIBUTIONS:
        raise ValueError("Known comparison and attribution required")
    parent = _score(comparison["parent_score"], "parent score")
    candidate = _score(comparison["candidate_score"], "candidate score")
    rules = policy["rules"]
    if comparison["attributed_to"] == "predictor" and comparison["kind"] not in rules["predictor_gain_comparisons"]:
        raise ValueError("Historical-to-rerun variation cannot be attributed to the predictor")
    if value["requested_claim"] != "none":
        if comparison["attributed_to"] != "predictor" or candidate <= parent:
            raise ValueError("Improvement claim requires a positive predictor-attributed delta")
    if (value["requested_claim"] == "confirmed_improvement"
            and rules["confirmation_requires_independent_panel"]
            and value["panel_status"] != "independent"):
        raise ValueError("Confirmation requires an independent panel")
    if comparison["kind"] == "independent_confirmation" and value["panel_status"] != "independent":
        raise ValueError("Independent comparison requires an independent panel")

    children = value["children"]
    if not isinstance(children, list) or len(children) != rules["required_child_count"]:
        raise ValueError("Exactly sixteen proposal children required")
    node_ids = set()
    families = {}
    parameter_only = 0
    information_children = 0
    for index, child in enumerate(children):
        if not isinstance(child, dict) or set(child) != CHILD_FIELDS:
            raise ValueError("Exact proposal-child fields required")
        node_id = child["node_id"]
        if not isinstance(node_id, str) or IDENTIFIER.fullmatch(node_id) is None or node_id in node_ids:
            raise ValueError("Distinct bounded child IDs required")
        node_ids.add(node_id)
        _text(child["mechanism_family"], f"children[{index}].mechanism_family", 200)
        _text(child["research_question"], f"children[{index}].research_question")
        if child["changed_stage"] not in STAGES or child["evidence_quality_basis"] not in QUALITY:
            raise ValueError("Known changed stage and evidence-quality basis required")
        if type(child["parameter_only"]) is not bool or child["role"] not in ROLES:
            raise ValueError("Boolean parameter_only and known role required")
        if (child["evidence_quality_basis"] == "quantity"
                and child["role"] != "negative_control"
                and not rules["quantity_positive_gate_allowed"]):
            raise ValueError("Evidence quantity may only be a negative control")
        families[child["mechanism_family"]] = families.get(child["mechanism_family"], 0) + 1
        parameter_only += child["parameter_only"]
        information_children += child["changed_stage"] in {"information_acquisition", "evidence_selection"}

    if value["prior_nonadvancing_levels"] >= rules["plateau_trigger_nonadvancing_levels"]:
        if len(families) < rules["minimum_mechanism_families_after_plateau"]:
            raise ValueError("Post-plateau frontier requires method-diverse mechanism families")
        if max(families.values()) > rules["maximum_children_per_mechanism_family_after_plateau"]:
            raise ValueError("Post-plateau mechanism family exceeds its child limit")
        if parameter_only > rules["maximum_parameter_only_children_after_plateau"]:
            raise ValueError("Post-plateau frontier has too many parameter-only children")
        if information_children < rules["minimum_information_children_after_plateau"]:
            raise ValueError("Post-plateau frontier requires information-seeking children")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--proposal", required=True)
    args = parser.parse_args(argv)
    policy = json.loads(Path(args.policy).read_text())
    proposal = json.loads(Path(args.proposal).read_text())
    validate_proposal(proposal, policy)
    print(json.dumps({"proposal_id": proposal["proposal_id"], "valid": True}, sort_keys=True))


if __name__ == "__main__":
    main()

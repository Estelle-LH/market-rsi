"""Validate the candidate-independent Round18 root template."""

from __future__ import annotations

import earnings_frontier16 as frontier


SCHEMA = "earnings_round18_root_template_v1"
REQUIRED_ALIASES = {
    "frozen_candidate", "candidate_R", "candidate_H", "fresh_comparison",
    "frozen_split", "sealed_researcher_copy", "sealed_harness_copy",
    "sealed_scorer_copy", "sealed_qa_copy", "sealed_forecaster_copy",
    "round0_comparator", "closure_v4", "fresh_finalizer", "budget_amendment",
    "model_budget_amendment", "additional_budget_amendment",
}
BLOCKERS = [
    "round18_source_unpublished",
    "real_frontier_uncreated",
    "source_review_and_canary_missing",
    "candidate_specific_evaluation_plan_missing",
    "runtime_input_and_count_missing",
    "fixed_owner_window_missing",
    "live_admission_missing",
]


def validate(public_summary, bridge_receipt, template):
    if public_summary.get("schema") != "round17_fresh_reproduction_public_summary_v1":
        raise ValueError("Exact Round17 public reproduction summary required")
    if bridge_receipt.get("schema") != "round18_local_bridge_public_receipt_v1":
        raise ValueError("Exact Round18 bridge receipt required")
    fields = {"schema", "experiment_id", "root", "public_summary", "local_bridge",
              "artifact_aliases", "tree_policy", "evaluation_policy", "budget_policy",
              "prospective_source", "candidate_status", "launch_status", "blockers"}
    if not isinstance(template, dict) or set(template) != fields or template["schema"] != SCHEMA:
        raise ValueError("Exact Round18 root template required")
    frontier._identifier(template["experiment_id"], "experiment ID")
    root = template["root"]
    root_fields = {"node_id", "candidate_id", "historical_source_commit", "R_sha256",
                   "H_sha256", "prediction_reference_score", "interpretation"}
    if not isinstance(root, dict) or set(root) != root_fields:
        raise ValueError("Exact Round18 root fields required")
    frontier._identifier(root["node_id"], "root node ID")
    expected = {"candidate_id": public_summary["candidate_id"],
                "historical_source_commit": public_summary["source_commit"],
                "R_sha256": public_summary["R_sha256"],
                "H_sha256": public_summary["H_sha256"],
                "prediction_reference_score": public_summary["fresh_reproduction"]["mean"]}
    if any(root[key] != value for key, value in expected.items()):
        raise ValueError("Round18 root differs from the verified 3.24 reproduction")
    if root["interpretation"] != "run_variance_reference_not_algorithmic_gain":
        raise ValueError("The 3.24 reproduction must retain its variance interpretation")
    frontier._binding(template["public_summary"], "public reproduction summary")
    local = template["local_bridge"]
    if (not isinstance(local, dict) or set(local) != {"receipt", "bridge_sha256", "status"}
            or local["bridge_sha256"] != bridge_receipt["bridge_sha256"]
            or local["status"] != "VERIFIED_IDLE"
            or bridge_receipt["status"] != "VERIFIED_IDLE"
            or bridge_receipt["source_commit"] != root["historical_source_commit"]):
        raise ValueError("Root template must bind the verified idle local bridge")
    frontier._binding(local["receipt"], "local bridge public receipt")
    aliases = template["artifact_aliases"]
    if not isinstance(aliases, dict) or set(aliases) != REQUIRED_ALIASES:
        raise ValueError("Every required private artifact alias must be declared")
    if set(aliases.values()) != REQUIRED_ALIASES:
        raise ValueError("Artifact aliases cannot substitute or duplicate private bindings")
    if template["tree_policy"] != {"children_per_level": 16, "retain_global": 3,
                                    "compatible_combinations": True,
                                    "prediction_champion_separate": True,
                                    "sibling_memory_isolated": True}:
        raise ValueError("Frozen 16-to-3 tree policy required")
    if template["evaluation_policy"] != {"discovery_companies": 25,
                                          "discovery_targets": 125,
                                          "discovery_exposure": "reused_training",
                                          "confirmation": "separate_sealed_panel",
                                          "metric": "company_equal_fractional_award_v1"}:
        raise ValueError("Frozen Discovery and confirmation policy required")
    if template["budget_policy"] != {"ledger": "sole_existing_ledger",
                                      "repeat_registration": False,
                                      "shared_window_limit_nano_usd": 5_000_000_000,
                                      "new_funds_registered": False}:
        raise ValueError("Existing budget and original shared-window policy required")
    if template["prospective_source"] != {"commit": None, "annotated_tag": None,
                                           "published": False}:
        raise ValueError("Candidate-independent template cannot fabricate a Source release")
    if (template["candidate_status"] != "UNCREATED"
            or template["launch_status"] != "BLOCKED"
            or template["blockers"] != BLOCKERS):
        raise ValueError("Draft root must preserve every unresolved launch blocker")
    return template

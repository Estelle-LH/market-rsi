"""Advance only semantically compatible follow-ups from the frozen 3.52 sweep."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_semantic_followups_v1"


def semantic_mismatches(target, evidence):
    fields = ("metric", "period_months", "entity_scope", "unit")
    return [field for field in fields if target[field] != evidence[field]]


def _observation(sweep, company_id, target_id, candidate_value):
    matches = [row for row in sweep["observations"]
               if row["company_id"] == company_id
               and row["target_id"] == target_id
               and row["candidate_value"] == candidate_value]
    if len(matches) != 1:
        raise ValueError("Expected one exact frozen sweep observation")
    return matches[0]


def run(package, bundle, parent_path, sweep_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    parent_path = Path(parent_path).resolve()
    sweep_path = Path(sweep_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(parent_path)
    sweep = read(sweep_path)
    if sweep["additional_panel_opened"] or sweep["candidate_claim"]:
        raise ValueError("Requires the exact development-only localization sweep")

    visible = bundle / "private/evaluation-inputs/visible"
    matthews = visible / "CIK0000063296/filings/8-K_2025-12-31_0001193125-25-338050.md"
    wafd_q1 = visible / "CIK0000936528/filings/10-Q_2025-02-04_0000936528-25-000040.md"
    wafd_q2 = visible / "CIK0000936528/filings/10-Q_2025-05-02_0000936528-25-000063.md"
    wafd_q3 = visible / "CIK0000936528/filings/10-Q_2025-08-05_0000936528-25-000086.md"
    wafd_10k = visible / "CIK0000936528/filings/10-K_2025-11-18_0000936528-25-000117.md"
    lifevantage = visible / "CIK0000849146/filings/10-Q_2025-11-04_0001628280-25-048792.md"
    checks = [
        (matthews, "Warehouse Automation business generated sales of $72 million in fiscal 2025"),
        (wafd_q1, "principal repayments and maturities of $114,882,000"),
        (wafd_q2, "principal repayments and maturities of $239,903,000"),
        (wafd_q3, "principal repayments and maturities of $412,578,000"),
        (wafd_10k, "principal repayments and maturities of $561,808,000"),
        (lifevantage, "| Protandim^®^ product line | $22057 | $24198 |"),
    ]
    for path, text in checks:
        if text not in path.read_text():
            raise ValueError(f"Expected public semantic evidence missing from {path.name}")

    matthews_target = {"metric": "industrial_technologies_segment_sales",
                       "period_months": 3, "entity_scope": "reportable_segment",
                       "unit": "thousands_usd"}
    matthews_evidence = {"metric": "warehouse_automation_business_sales",
                         "period_months": 12, "entity_scope": "disposed_business",
                         "unit": "thousands_usd"}
    matthews_mismatches = semantic_mismatches(matthews_target, matthews_evidence)
    if matthews_mismatches != ["metric", "period_months", "entity_scope"]:
        raise ValueError("Matthews semantic collision was not reproduced")

    candidates = [
        _observation(sweep, "CIK0000936528", "T005", "125000000"),
        _observation(sweep, "CIK0000849146", "T004", "21800"),
    ]
    digi_localization = _observation(sweep, "CIK0000854775", "T002", "350")
    if any(D(row["delta_points"]) <= 0 or len(row["source_families"]) < 2
           for row in candidates):
        raise ValueError("Candidate lacks positive localization or multi-family support")
    frozen = [{
        "node_id": f"advisor352-semantic-child-{index:02d}",
        "company_id": row["company_id"], "target_id": row["target_id"],
        "target_title": row["target_title"], "parent_value": row["parent_value"],
        "candidate_value": row["candidate_value"],
        "source_families": row["source_families"],
        "localized_delta_points": row["delta_points"],
    } for index, row in enumerate(candidates)]
    rejected = [{
        "company_id": "CIK0000063296", "target_id": "T005",
        "candidate_value": "72000", "localized_delta_points": "1.0",
        "decision": "reject_semantic_collision",
        "mismatches": matthews_mismatches,
        "evidence_path": str(matthews.relative_to(bundle)),
        "evidence_sha256": sha256(matthews),
    }]
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "sweep_result_sha256": sha256(sweep_path),
        "candidates": frozen, "rejected": rejected,
        "mechanism_only_reversion": {
            "company_id": digi_localization["company_id"],
            "target_id": digi_localization["target_id"],
            "from_value": digi_localization["candidate_value"],
            "to_value": digi_localization["parent_value"],
            "reason": "No same-definition historical quarterly series exists.",
        },
        "selection_rule": (
            "positive frozen value, support from at least two public families, and no "
            "known metric/period/entity/unit collision"
        ),
        "evaluation_scope": "reused_panel_discovery", "additional_panel_opened": False,
        "provider_calls": 0, "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        combined = parent
        outcomes = []
        for spec in frozen:
            before = coauthor.scores(bundle, combined)
            combined = apply_atomic(combined, spec)
            after = coauthor.scores(bundle, combined)
            outcomes.append({**spec, "score_vs_previous": _score_summary(
                before, after, parent if len(outcomes) == 0 else previous, combined)})
            previous = combined
        combined_scores = coauthor.scores(bundle, combined)
        mechanism = apply_atomic(combined, {
            "company_id": digi_localization["company_id"],
            "target_id": digi_localization["target_id"],
            "candidate_value": digi_localization["parent_value"],
        })
        mechanism_scores = coauthor.scores(bundle, mechanism)
    finally:
        sys.path.pop(0)
    candidate_binding = _write(output, "candidates/semantic-combined.json", combined)
    mechanism_binding = _write(output, "candidates/mechanism-combined.json", mechanism)
    combined_score = _score_summary(parent_scores, combined_scores, parent, combined)
    mechanism_score = _score_summary(parent_scores, mechanism_scores, parent, mechanism)
    result = {
        "schema": SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score, "parent_score": {
            "points": str(sum(parent_scores.values())),
            "mean": str(sum(parent_scores.values()) / D(25)),
        },
        "outcomes": outcomes, "rejected": rejected,
        "combined_candidate": candidate_binding, "combined_score": combined_score,
        "prediction_champion_id": "advisor352-semantic-combined",
        "mechanism_candidate": mechanism_binding, "mechanism_score": mechanism_score,
        "mechanism_champion_id": "advisor352-mechanism-combined",
        "evaluation_scope": "reused_panel_discovery", "confirmation_claim": False,
        "additional_panel_opened": False, "provider_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "sweep_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.sweep_path,
                 args.output, args.source_commit)
    print(json.dumps({"combined_score": result["combined_score"],
                      "mechanism_score": result["mechanism_score"],
                      "rejected": result["rejected"],
                      "provider_calls": 0, "cost_nano_usd": 0}, sort_keys=True))


if __name__ == "__main__":
    main()

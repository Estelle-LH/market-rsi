"""Evaluate frozen global reporting-precision rules on the 3.64 parent."""

from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal as D, ROUND_HALF_UP
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import read, sha256


SCHEMA = "advisor352_precision_rules_v1"
POLICIES = [
    {"id": "amount-sig2", "amount_sig": 2},
    {"id": "amount-sig3", "amount_sig": 3},
    {"id": "amount-sig4", "amount_sig": 4},
    {"id": "all-sig3", "all_sig": 3},
    {"id": "kind-standard", "amount_sig": 3, "count_places": 0,
     "per_share_places": 2, "percentage_places": 1, "bps_places": 0},
    {"id": "kind-conservative", "amount_sig": 4, "count_places": 0,
     "per_share_places": 2, "percentage_places": 2, "bps_places": 0},
    {"id": "kind-coarse", "amount_sig": 2, "count_places": 0,
     "per_share_places": 1, "percentage_places": 1, "bps_multiple": 25},
]


def round_significant(value, digits):
    value = D(value)
    if value == 0:
        return value
    exponent = value.copy_abs().adjusted() - digits + 1
    return value.quantize(D(1).scaleb(exponent), rounding=ROUND_HALF_UP)


def round_places(value, places):
    return D(value).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def round_multiple(value, multiple):
    multiple = D(multiple)
    return (D(value) / multiple).quantize(D(1), rounding=ROUND_HALF_UP) * multiple


def policy_value(value, kind, policy):
    if "all_sig" in policy:
        return round_significant(value, policy["all_sig"])
    if kind == "amount" and "amount_sig" in policy:
        return round_significant(value, policy["amount_sig"])
    if kind + "_places" in policy:
        return round_places(value, policy[kind + "_places"])
    if kind + "_multiple" in policy:
        return round_multiple(value, policy[kind + "_multiple"])
    return D(value)


def apply_policy(parent, fixed, policy):
    candidate = deepcopy(parent)
    changed = []
    for company_id, record in candidate.items():
        for row in record["predictions"]:
            target_id = row["target_id"]
            before = D(str(row["predicted_value"]))
            after = policy_value(before, fixed[company_id][target_id]["kind"], policy)
            if after != before:
                row["predicted_value"] = format(after, "f")
                changed.append({"company_id": company_id, "target_id": target_id,
                                "before": format(before, "f"), "after": format(after, "f")})
    return candidate, changed


def run(package, bundle, parent_path, fixed_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    parent_path = Path(parent_path).resolve()
    fixed_path = Path(fixed_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(parent_path)
    fixed = read(fixed_path)["companies"]
    if set(parent) != set(fixed) or len(parent) != 25:
        raise ValueError("Expected exact 25-company panel")
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "fixed_inputs_sha256": sha256(fixed_path), "policies": POLICIES,
        "selection_rule": "Apply each frozen reporting-precision rule to all eligible targets.",
        "evaluation_scope": "reused_panel_global_rule_discovery",
        "additional_panel_opened": False, "provider_calls": 0, "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        outcomes = []
        for policy in POLICIES:
            candidate, changed = apply_policy(parent, fixed, policy)
            scores = coauthor.scores(bundle, candidate)
            binding = _write(output, f"candidates/{policy['id']}.json", candidate)
            outcomes.append({
                "policy": policy, "changed_targets": len(changed),
                "changes_sha256": hashlib.sha256(canonical(changed)).hexdigest(),
                "candidate": binding,
                "score": _score_summary(parent_scores, scores, parent, candidate),
            })
    finally:
        sys.path.pop(0)

    best = max(outcomes, key=lambda row: (D(row["score"]["points"]), -row["changed_targets"], row["policy"]["id"]))
    parent_points = sum(parent_scores.values())
    promoted = D(best["score"]["points"]) > parent_points
    result = {
        "schema": SCHEMA, "stage": "global_precision_level_complete",
        "source_commit": source_commit, "pre_score_lock": pre_score,
        "parent": {"points": str(parent_points), "mean": str(parent_points / D(25))},
        "outcomes": outcomes, "best_policy": best["policy"]["id"],
        "best_score": best["score"],
        "decision": "promote_global_precision_rule" if promoted else "reject_global_precision_rules",
        "evaluation_scope": "reused_panel_global_rule_discovery",
        "confirmation_claim": False, "additional_panel_opened": False,
        "provider_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "fixed_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.fixed_path,
                 args.output, args.source_commit)
    print(json.dumps({
        "parent": result["parent"], "best_policy": result["best_policy"],
        "best_score": result["best_score"], "decision": result["decision"],
        "outcomes": [{"policy": row["policy"]["id"], "changed_targets": row["changed_targets"],
                      "points": row["score"]["points"], "mean": row["score"]["mean"]}
                     for row in result["outcomes"]],
    }, sort_keys=True))


if __name__ == "__main__":
    main()

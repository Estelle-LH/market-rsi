"""Run a fourth 16-child Discovery level using evidence consistency.

The preceding level showed that unconditional agreement-side scaling plateaued.
This level keeps the 3.32 incumbent and asks whether a stronger correction is
useful only when coverage, novelty and cross-family opposition jointly support
it.  All rules are issuer- and target-agnostic and locked before scoring.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import ROOT_POLICY, _select, _write, digest, tolerance
from earnings_advisor330_level3 import _evidence_summary, _score_summary


LEVEL4_SCHEMA = "advisor330_discovery_level4_v1"
INCUMBENT_MEAN = D("3.32")
SELECTED_LEVEL3 = (
    "advisor330-l3-child-00",
    "advisor330-l3-child-04",
    "advisor330-l3-child-08",
)


def level4_specs():
    recipes = (
        ("high_confidence_cap", [SELECTED_LEVEL3[0]], "cap_multiplier",
         ("0.25", "0.50", "0.75", "1.00")),
        ("high_confidence_gain", [SELECTED_LEVEL3[1]], "gain_scale",
         ("0", "0.25", "0.50", "0.625")),
        ("family_opposition_gate", [SELECTED_LEVEL3[2]], "minimum_opposition_votes",
         ("5", "6", "7", "8")),
        ("compatible_confidence_recombination",
         [SELECTED_LEVEL3[0], SELECTED_LEVEL3[1]], "minimum_novelty_share",
         ("0.20", "0.35", "0.50", "0.65")),
    )
    rows = []
    for family, parents, field, values in recipes:
        for value in values:
            rows.append({
                "node_id": f"advisor330-l4-child-{len(rows):02d}",
                "name": f"{family}-{field}-{value}",
                "mechanism_family": family,
                "parent_ids": parents,
                "changed_field": field,
                "changed_value": value,
                "high_confidence_definition": {
                    "direction_center_disagreement": True,
                    "minimum_coverage": "1.50",
                    "minimum_novelty_share": "0.50",
                    "minimum_opposition_votes": 6,
                    "minimum_center_gap_to_dispersion": "2.0",
                },
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16 or len({row["node_id"] for row in rows}) != 16:
        raise AssertionError("Sixteen level-four recipes required")
    if {parent for row in rows for parent in row["parent_ids"]} != set(SELECTED_LEVEL3):
        raise AssertionError("Level four must use exactly the selected level-three parents")
    if len({digest({"parents": row["parent_ids"], "field": row["changed_field"],
                    "value": row["changed_value"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-four recipes required")
    return rows


def _base_policy(spec, disagreement, agreement, coverage, novelty_share):
    policy = deepcopy(ROOT_POLICY)
    family = spec["mechanism_family"]
    if family == "high_confidence_cap":
        if disagreement and coverage >= D("0.75"):
            policy["gain_scale"] = "0.75"
        elif agreement and coverage >= D("0.75"):
            policy["gain_scale"] = "1.10"
    elif family == "high_confidence_gain":
        if disagreement and coverage >= D("0.75"):
            policy["cap_multiplier"] = "1.5"
        elif agreement and coverage >= D("0.75"):
            policy["cap_multiplier"] = "2.5"
    elif family == "family_opposition_gate":
        if disagreement and coverage >= D("0.75") and novelty_share >= D("0.05"):
            policy.update({"gain_scale": "0.75", "prior_buffer": "0.5"})
    elif family == "compatible_confidence_recombination":
        if disagreement and coverage >= D("0.75"):
            policy["gain_scale"] = "0.75"
        elif agreement and coverage >= D("0.75"):
            policy.update({"gain_scale": "1.10", "cap_multiplier": "2.5"})
    else:
        raise ValueError("Unknown level-four mechanism")
    return policy


def _high_confidence(spec, disagreement, coverage, novelty_share,
                     opposition_votes, center_gap_ratio):
    gate = spec["high_confidence_definition"]
    minimum_votes = int(gate["minimum_opposition_votes"])
    minimum_novelty = D(gate["minimum_novelty_share"])
    if spec["mechanism_family"] == "family_opposition_gate":
        minimum_votes = int(D(spec["changed_value"]))
        minimum_novelty = D("0.05")
    if spec["mechanism_family"] == "compatible_confidence_recombination":
        minimum_novelty = D(spec["changed_value"])
    return (
        disagreement
        and coverage >= D(gate["minimum_coverage"])
        and novelty_share >= minimum_novelty
        and opposition_votes >= minimum_votes
        and center_gap_ratio >= D(gate["minimum_center_gap_to_dispersion"])
    )


def apply_level4_policy(companies, baseline, revisions, spec):
    result = {}
    for issuer, prior in baseline.items():
        rows = []
        for row in prior["predictions"]:
            target = row["target_id"]
            x = D(str(row["predicted_value"]))
            facts = revisions[issuer][target]
            coverage, novelty, weights = _evidence_summary(facts)
            novelty_share = novelty / coverage if coverage else D(0)
            inputs = companies[issuer][target]
            centers = [median(D(str(item)) for item in draws)
                       for draws in inputs["families"].values()]
            center = median(centers)
            dispersion = median(abs(item - center) for item in centers)
            delta = D(facts["fresh_point"]) - D(facts["shown_point"])
            product = delta * (center - x)
            disagreement = product < 0
            agreement = product > 0
            opposition_votes = sum((item - x) * delta < 0 for item in centers)
            center_gap_ratio = abs(center - x) / max(
                dispersion, tolerance(x, inputs["kind"]))
            policy = _base_policy(spec, disagreement, agreement, coverage, novelty_share)
            if _high_confidence(spec, disagreement, coverage, novelty_share,
                                opposition_votes, center_gap_ratio):
                family = spec["mechanism_family"]
                if family == "high_confidence_cap":
                    policy["cap_multiplier"] = spec["changed_value"]
                elif family == "high_confidence_gain":
                    policy["gain_scale"] = spec["changed_value"]
                elif family == "family_opposition_gate":
                    policy.update({"gain_scale": "0.75", "prior_buffer": "0.5"})
                else:
                    policy.update({"gain_scale": "0.75", "cap_multiplier": "1.0"})
            elif spec["mechanism_family"] == "family_opposition_gate" and disagreement:
                policy = deepcopy(ROOT_POLICY)
            gain = D(0)
            if coverage and facts["original_forecast"]:
                if novelty_share >= D(str(policy["minimum_novelty_share"])):
                    denominator = coverage + D(str(policy["prior_buffer"])) * max(weights)
                    gain = D(str(policy["gain_scale"])) * novelty / denominator
            limit = D(str(policy["cap_multiplier"])) * max(
                dispersion, tolerance(x, inputs["kind"]))
            amount = x + gain * max(-limit, min(limit, delta))
            rows.append({"target_id": target, "predicted_value": format(amount, "f")})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level2, level3, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level3 = Path(level3).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level3 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(SELECTED_LEVEL3)
            or prior["prediction_champion_id"] != "advisor330-l2-child-00"
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-three plateau required")
    level3_manifest_sha = hashlib.sha256((level3 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent_predictions = json.loads(
            (level2 / "candidates/advisor330-l2-child-00.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent_predictions)
    finally:
        sys.path.pop(0)
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")

    specs = level4_specs()
    prescore = {
        "schema": LEVEL4_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level3_manifest_sha256": level3_manifest_sha,
        "incumbent": {"node_id": "advisor330-l2-child-00", "mean": "3.32"},
        "selected_level3_parents": list(SELECTED_LEVEL3),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    prescore_binding = _write(output, "pre-score-lock.json", prescore)
    outcomes = []
    for spec in specs:
        predictions = apply_level4_policy(panel, baseline, revisions, spec)
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, incumbent_scores, scores,
                               root_predictions, incumbent_predictions, predictions)
        evidence = {
            "schema": LEVEL4_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({
                "parents": spec["parent_ids"],
                "field": spec["changed_field"],
                "value": spec["changed_value"],
                "gate": spec["high_confidence_definition"],
            }),
            "candidate": candidate_binding,
            "score": score,
            "evaluation_scope": "reused_panel_discovery",
            "api_calls": 0,
            "cost_nano_usd": 0,
            "private_truth_emitted": False,
        }
        evidence_binding = _write(output, f"evidence/{spec['node_id']}.json", evidence)
        outcomes.append({**spec, "candidate": candidate_binding,
                         "evidence": evidence_binding, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    lessons = [{
        "node_id": row["node_id"],
        "parent_ids": row["parent_ids"],
        "mechanism_family": row["mechanism_family"],
        "lesson": (f"{row['name']} changed incumbent mean by "
                   f"{row['score']['delta_mean_vs_incumbent']}"),
        "decision": ("advance_discovery_branch"
                     if D(row["score"]["delta_mean_vs_incumbent"]) > 0
                     else "retain_for_diagnosis"),
        "evidence": row["evidence"],
    } for row in selected]
    memory_binding = _write(output, "memory/shared-memory-level5.json", {
        "schema": LEVEL4_SCHEMA,
        "stage": "selected_only_memory",
        "incumbent": "advisor330-l2-child-00",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": lessons,
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    improves = D(best["score"]["mean"]) > INCUMBENT_MEAN
    result = {
        "schema": LEVEL4_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level3_manifest_sha256": level3_manifest_sha,
        "pre_score_lock": prescore_binding,
        "incumbent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improves else "advisor330-l2-child-00",
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in (
            "node_id", "name", "mechanism_family", "parent_ids", "changed_field",
            "changed_value", "candidate", "evidence", "score"
        )} for row in outcomes],
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    result_binding = _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": LEVEL4_SCHEMA,
        "stage": "manifest",
        "result": result_binding,
        "file_index": {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                       for name in files},
        "api_calls": 0,
        "cost_nano_usd": 0,
        "private_paths_emitted": False,
        "private_truth_emitted": False,
    })
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--level2", required=True)
    parser.add_argument("--level3", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level3,
                 args.output, args.source_commit)
    print(json.dumps({
        "children_evaluated": result["children_evaluated"],
        "selected_node_ids": result["selected_node_ids"],
        "best_node_id": result["best_node_id"],
        "best_score": result["best_score"],
        "prediction_champion_id": result["prediction_champion_id"],
        "api_calls": result["api_calls"],
        "cost_nano_usd": result["cost_nano_usd"],
    }, indent=2))


if __name__ == "__main__":
    main()

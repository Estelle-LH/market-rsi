"""Run a third 16-child Discovery level from the frozen 3.32 frontier.

The reused panel remains Discovery-only.  Children are declared before score
access and may use only the three selected level-two mechanisms.  This level
tests generic agreement-side trust, novelty gating and compatible recombination;
it never introduces issuer or target exceptions.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import (
    ROOT_POLICY,
    _select,
    _write,
    digest,
    tolerance,
)


LEVEL3_SCHEMA = "advisor330_discovery_level3_v1"
INCUMBENT_MEAN = D("3.32")
INCUMBENT_POINTS = D("83.0")
SELECTED_LEVEL2 = (
    "advisor330-l2-child-00",
    "advisor330-l2-child-08",
    "advisor330-l2-child-12",
)


def level3_specs():
    rows = []
    recipes = (
        ("agreement_gain", [SELECTED_LEVEL2[0]], "agreement_gain_scale",
         ("1.10", "1.25", "1.50", "2.00")),
        ("agreement_cap", [SELECTED_LEVEL2[1]], "agreement_cap_multiplier",
         ("2.50", "3.00", "4.00", "5.00")),
        ("disagreement_novelty", [SELECTED_LEVEL2[2]], "minimum_novelty_share",
         ("0.05", "0.10", "0.20", "0.40")),
        ("gain_cap_recombination", [SELECTED_LEVEL2[0], SELECTED_LEVEL2[1]],
         "minimum_coverage", ("0.75", "1.00", "1.25", "1.50")),
    )
    index = 0
    for family, parents, field, values in recipes:
        for value in values:
            rows.append({
                "node_id": f"advisor330-l3-child-{index:02d}",
                "name": f"{family}-{field}-{value}",
                "mechanism_family": family,
                "parent_ids": parents,
                "changed_field": field,
                "changed_value": value,
                "hypothesis": (
                    f"Changing {field} to {value} within the selected {family} "
                    "mechanism improves the reused-panel mean beyond 3.32."
                ),
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
            index += 1
    if len(rows) != 16:
        raise AssertionError("Sixteen level-three recipes required")
    if {parent for row in rows for parent in row["parent_ids"]} != set(SELECTED_LEVEL2):
        raise AssertionError("Level three must use exactly the selected level-two parents")
    if len({digest({"parents": row["parent_ids"], "field": row["changed_field"],
                    "value": row["changed_value"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-three recipes required")
    return rows


def _evidence_summary(facts):
    coverage = D(0)
    novelty = D(0)
    weights = []
    for evidence in facts["candidate_rows"]:
        weight = D(evidence["weight"])
        missing = D(evidence["previously_uncaptured"])
        if weight <= 0 or not D(0) <= missing <= D(1) or type(evidence["opened"]) is not bool:
            raise ValueError("Invalid evidence row")
        weights.append(weight)
        if evidence["opened"]:
            coverage += weight
            novelty += weight * missing
    return coverage, novelty, weights


def _policy_for(spec, disagreement, agreement, coverage, novelty_share):
    policy = deepcopy(ROOT_POLICY)
    family = spec["mechanism_family"]
    value = D(spec["changed_value"])
    if family == "agreement_gain":
        if disagreement and coverage >= D("0.75"):
            policy["gain_scale"] = "0.75"
        elif agreement and coverage >= D("0.75"):
            policy["gain_scale"] = spec["changed_value"]
    elif family == "agreement_cap":
        if disagreement and coverage >= D("0.75"):
            policy["cap_multiplier"] = "1.5"
        elif agreement and coverage >= D("0.75"):
            policy["cap_multiplier"] = spec["changed_value"]
    elif family == "disagreement_novelty":
        if (disagreement and coverage >= D("0.75")
                and novelty_share >= value):
            policy.update({"gain_scale": "0.75", "prior_buffer": "0.5"})
    elif family == "gain_cap_recombination":
        if disagreement and coverage >= value:
            policy.update({"gain_scale": "0.75", "cap_multiplier": "1.5"})
    else:
        raise ValueError("Unknown level-three mechanism")
    return policy


def apply_level3_policy(companies, baseline, revisions, spec):
    if baseline.keys() != revisions.keys():
        raise ValueError("Issuer identifiers differ")
    result = {}
    for issuer, prior in baseline.items():
        rows = []
        allowed = {row["target_id"] for row in prior["predictions"]}
        if allowed != revisions[issuer].keys():
            raise ValueError(f"Target identifiers differ for {issuer}")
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
            direction_product = delta * (center - x)
            policy = _policy_for(
                spec,
                disagreement=direction_product < 0,
                agreement=direction_product > 0,
                coverage=coverage,
                novelty_share=novelty_share,
            )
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


def _score_summary(root_scores, incumbent_scores, scores, root_predictions,
                   incumbent_predictions, predictions):
    root_points = sum(root_scores.values())
    incumbent_points = sum(incumbent_scores.values())
    points = sum(scores.values())
    company_counts = Counter(
        "higher" if scores[key] > incumbent_scores[key]
        else "lower" if scores[key] < incumbent_scores[key] else "tied"
        for key in scores
    )
    changed_root = 0
    changed_incumbent = 0
    for issuer in predictions:
        candidate = {row["target_id"]: row["predicted_value"]
                     for row in predictions[issuer]["predictions"]}
        root = {row["target_id"]: row["predicted_value"]
                for row in root_predictions[issuer]["predictions"]}
        incumbent = {row["target_id"]: row["predicted_value"]
                     for row in incumbent_predictions[issuer]["predictions"]}
        changed_root += sum(candidate[key] != root[key] for key in candidate)
        changed_incumbent += sum(candidate[key] != incumbent[key] for key in candidate)
    return {
        "points": str(points),
        "mean": str(points / D(25)),
        "delta_points_vs_root": str(points - root_points),
        "delta_mean_vs_root": str((points - root_points) / D(25)),
        "delta_points_vs_incumbent": str(points - incumbent_points),
        "delta_mean_vs_incumbent": str((points - incumbent_points) / D(25)),
        "changed_targets_vs_root": changed_root,
        "changed_targets_vs_incumbent": changed_incumbent,
        "companies_vs_incumbent": {
            key: company_counts.get(key, 0) for key in ("higher", "lower", "tied")
        },
    }


def run(package, bundle, level2, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    level2_result = json.loads((level2 / "result.json").read_text())
    if (level2_result["selected_node_ids"] != list(SELECTED_LEVEL2)
            or level2_result["prediction_champion_id"] != SELECTED_LEVEL2[0]
            or D(level2_result["best_score"]["mean"]) != INCUMBENT_MEAN
            or level2_result["evaluation_scope"] != "reused_panel_discovery"):
        raise ValueError("Exact completed level-two selection required")
    level2_manifest_sha = hashlib.sha256((level2 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent_predictions = json.loads(
            (level2 / "candidates" / f"{SELECTED_LEVEL2[0]}.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent_predictions)
    finally:
        sys.path.pop(0)
    if sum(root_scores.values()) / D(25) != D("3.30"):
        raise ValueError("Expected verified 3.30 root")
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")

    specs = level3_specs()
    prescore = {
        "schema": LEVEL3_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level2_manifest_sha256": level2_manifest_sha,
        "incumbent": {"node_id": SELECTED_LEVEL2[0], "mean": "3.32"},
        "selected_level2_parents": list(SELECTED_LEVEL2),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    prescore_binding = _write(output, "pre-score-lock.json", prescore)

    outcomes = []
    for spec in specs:
        predictions = apply_level3_policy(panel, baseline, revisions, spec)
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
            "schema": LEVEL3_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({
                "parents": spec["parent_ids"],
                "field": spec["changed_field"],
                "value": spec["changed_value"],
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
    lessons = []
    for row in selected:
        delta = D(row["score"]["delta_mean_vs_incumbent"])
        lessons.append({
            "node_id": row["node_id"],
            "parent_ids": row["parent_ids"],
            "mechanism_family": row["mechanism_family"],
            "lesson": (
                f"{row['name']} improved the frozen 3.32 incumbent by {delta}."
                if delta > 0 else
                f"{row['name']} did not improve the frozen 3.32 incumbent."
            ),
            "decision": "advance_discovery_branch" if delta > 0 else "retain_for_diagnosis",
            "evidence": row["evidence"],
        })
    memory = {
        "schema": LEVEL3_SCHEMA,
        "stage": "selected_only_memory",
        "incumbent": SELECTED_LEVEL2[0],
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": lessons,
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    }
    memory_binding = _write(output, "memory/shared-memory-level4.json", memory)
    improves = D(best["score"]["mean"]) > INCUMBENT_MEAN
    result = {
        "schema": LEVEL3_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level2_manifest_sha256": level2_manifest_sha,
        "pre_score_lock": prescore_binding,
        "incumbent": {"node_id": SELECTED_LEVEL2[0], "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improves else SELECTED_LEVEL2[0],
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in (
            "node_id", "name", "mechanism_family", "parent_ids",
            "changed_field", "changed_value", "candidate", "evidence", "score"
        )} for row in outcomes],
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    result_binding = _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    manifest = {
        "schema": LEVEL3_SCHEMA,
        "stage": "manifest",
        "result": result_binding,
        "file_index": {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                       for name in files},
        "api_calls": 0,
        "cost_nano_usd": 0,
        "private_paths_emitted": False,
        "private_truth_emitted": False,
    }
    _write(output, "manifest.json", manifest)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--level2", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.output, args.source_commit)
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

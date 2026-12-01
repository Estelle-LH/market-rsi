"""Run the second 16-child advisor-3.30 Discovery level.

Level two uses only the selected level-one mechanisms.  It applies their
mutations conditionally when fresh-search direction disagrees with the family
center and public evidence coverage meets a predeclared threshold.  Everything
else remains exactly at the 3.30 root policy.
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

from earnings_advisor330_discovery import (
    ROOT_POLICY,
    SCHEMA,
    _score_summary,
    _select,
    _write,
    canonical,
    digest,
    tolerance,
)


LEVEL2_SCHEMA = "advisor330_discovery_level2_v1"
THRESHOLDS = ("0.75", "1.00", "1.25", "1.50")
SELECTED_LEVEL1 = {
    "advisor330-child-01": {"gain_scale": "0.75"},
    "advisor330-child-04": {"prior_buffer": "0.5"},
    "advisor330-child-09": {"cap_multiplier": "1.5"},
}


def level2_specs():
    recipes = (
        ("conditional_gain", ["advisor330-child-01"], {"gain_scale": "0.75"}),
        ("conditional_shrinkage", ["advisor330-child-04"], {"prior_buffer": "0.5"}),
        ("conditional_cap", ["advisor330-child-09"], {"cap_multiplier": "1.5"}),
        ("conditional_gain_shrinkage", ["advisor330-child-01", "advisor330-child-04"],
         {"gain_scale": "0.75", "prior_buffer": "0.5"}),
    )
    rows = []
    index = 0
    for family, parents, changes in recipes:
        for threshold in THRESHOLDS:
            rows.append({
                "node_id": f"advisor330-l2-child-{index:02d}",
                "name": f"{family}-coverage-{threshold}",
                "mechanism_family": family,
                "parent_ids": parents,
                "conditional_changes": changes,
                "condition": {
                    "direction_center_disagreement": True,
                    "minimum_coverage": threshold,
                },
                "hypothesis": (
                    f"Apply {family} only when search direction disagrees with the family center "
                    f"and evidence coverage is at least {threshold}."
                ),
                "support_observation": "Reused-panel mean strictly exceeds 3.30.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.30.",
            })
            index += 1
    if len(rows) != 16 or len({digest({"parents": row["parent_ids"],
                                      "changes": row["conditional_changes"],
                                      "condition": row["condition"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-two recipes required")
    if {parent for row in rows for parent in row["parent_ids"]} != set(SELECTED_LEVEL1):
        raise AssertionError("Level two must use exactly the three selected parents")
    return rows


def apply_conditional_policy(companies, baseline, revisions, spec):
    if baseline.keys() != revisions.keys():
        raise ValueError("Issuer identifiers differ")
    result = {}
    threshold = D(spec["condition"]["minimum_coverage"])
    for issuer, prior in baseline.items():
        rows = []
        allowed = {row["target_id"] for row in prior["predictions"]}
        if allowed != revisions[issuer].keys():
            raise ValueError(f"Target identifiers differ for {issuer}")
        for row in prior["predictions"]:
            target = row["target_id"]
            x = D(str(row["predicted_value"]))
            facts = revisions[issuer][target]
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
            inputs = companies[issuer][target]
            centers = [median(D(str(value)) for value in draws)
                       for draws in inputs["families"].values()]
            center = median(centers)
            dispersion = median(abs(value - center) for value in centers)
            delta = D(facts["fresh_point"]) - D(facts["shown_point"])
            policy = deepcopy(ROOT_POLICY)
            if delta * (center - x) < 0 and coverage >= threshold:
                policy.update(spec["conditional_changes"])
            gain = D(0)
            if coverage and facts["original_forecast"]:
                novelty_share = novelty / coverage
                if novelty_share >= D(str(policy["minimum_novelty_share"])):
                    denominator = coverage + D(str(policy["prior_buffer"])) * max(weights)
                    gain = D(str(policy["gain_scale"])) * novelty / denominator
            limit = D(str(policy["cap_multiplier"])) * max(
                dispersion, tolerance(x, inputs["kind"]))
            amount = x + gain * max(-limit, min(limit, delta))
            rows.append({"target_id": target, "predicted_value": format(amount, "f")})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level1, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level1 = Path(level1).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    level1_result = json.loads((level1 / "result.json").read_text())
    if (level1_result["selected_node_ids"] != list(SELECTED_LEVEL1)
            or level1_result["prediction_champion_id"] != "advisor330-root"
            or level1_result["evaluation_scope"] != "reused_panel_discovery"):
        raise ValueError("Exact completed level-one selection required")
    level1_manifest_sha = hashlib.sha256((level1 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        root_scores = coauthor.scores(bundle, root_predictions)
    finally:
        sys.path.pop(0)
    if sum(root_scores.values()) / D(25) != D("3.30"):
        raise ValueError("Expected verified 3.30 root")

    specs = level2_specs()
    prescore = {
        "schema": LEVEL2_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level1_manifest_sha256": level1_manifest_sha,
        "root_mean": "3.30",
        "selected_level1_parents": list(SELECTED_LEVEL1),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    prescore_binding = _write(output, "pre-score-lock.json", prescore)

    outcomes = []
    for spec in specs:
        predictions = apply_conditional_policy(panel, baseline, revisions, spec)
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, scores, root_predictions, predictions)
        evidence = {
            "schema": LEVEL2_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({"parents": spec["parent_ids"],
                                      "changes": spec["conditional_changes"],
                                      "condition": spec["condition"]}),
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
        delta = D(row["score"]["delta_mean_vs_root"])
        lessons.append({
            "node_id": row["node_id"],
            "parent_ids": row["parent_ids"],
            "mechanism_family": row["mechanism_family"],
            "lesson": (f"{row['name']} improved reused-panel mean by {delta}."
                       if delta > 0 else
                       f"{row['name']} did not improve the 3.30 reused-panel root."),
            "decision": "advance_discovery_branch" if delta > 0 else "retain_for_diagnosis",
            "evidence": row["evidence"],
        })
    memory = {
        "schema": LEVEL2_SCHEMA,
        "stage": "selected_only_memory",
        "root": "advisor330-root",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": lessons,
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    }
    memory_binding = _write(output, "memory/shared-memory-level3.json", memory)
    result = {
        "schema": LEVEL2_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level1_manifest_sha256": level1_manifest_sha,
        "pre_score_lock": prescore_binding,
        "root": {"node_id": "advisor330-root", "mean": "3.30", "points": "82.5"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": (best["node_id"]
                                   if D(best["score"]["mean"]) > D("3.30")
                                   else "advisor330-root"),
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in ("node_id", "name", "mechanism_family",
                                                  "parent_ids", "conditional_changes", "condition",
                                                  "candidate", "evidence", "score")}
                     for row in outcomes],
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    result_binding = _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    manifest = {
        "schema": LEVEL2_SCHEMA,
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
    parser.add_argument("--level1", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level1, args.output, args.source_commit)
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

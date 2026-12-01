"""Run a fifth 16-child Discovery level for robust forecast blending.

This level changes the blend component rather than retuning evidence gain or
caps.  Each child starts from selected level-four predictions and applies one
generic blend toward the model-family center or original baseline.
"""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import _select, _write, digest
from earnings_advisor330_level3 import _evidence_summary, _score_summary


LEVEL5_SCHEMA = "advisor330_discovery_level5_v1"
INCUMBENT_MEAN = D("3.32")
SELECTED_LEVEL4 = (
    "advisor330-l4-child-00",
    "advisor330-l4-child-04",
    "advisor330-l4-child-12",
)


def level5_specs():
    recipes = (
        ("agreement_center_blend", [SELECTED_LEVEL4[0]], ("0.025", "0.05", "0.10", "0.20")),
        ("disagreement_center_blend", [SELECTED_LEVEL4[1]], ("0.025", "0.05", "0.10", "0.20")),
        ("low_novelty_baseline_shrink", [SELECTED_LEVEL4[2]], ("0.10", "0.25", "0.50", "0.75")),
        ("compatible_parent_center_blend", [SELECTED_LEVEL4[0], SELECTED_LEVEL4[1]],
         ("0.025", "0.05", "0.10", "0.20")),
    )
    rows = []
    for family, parents, values in recipes:
        for value in values:
            rows.append({
                "node_id": f"advisor330-l5-child-{len(rows):02d}",
                "name": f"{family}-alpha-{value}",
                "mechanism_family": family,
                "parent_ids": parents,
                "changed_field": "blend_alpha",
                "changed_value": value,
                "minimum_coverage": "0.75",
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16:
        raise AssertionError("Sixteen level-five recipes required")
    if {parent for row in rows for parent in row["parent_ids"]} != set(SELECTED_LEVEL4):
        raise AssertionError("Level five must use exactly selected level-four parents")
    if len({digest({"family": row["mechanism_family"], "parents": row["parent_ids"],
                    "alpha": row["changed_value"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-five recipes required")
    return rows


def apply_blend(companies, baseline, revisions, parent_predictions, spec):
    alpha = D(spec["changed_value"])
    family = spec["mechanism_family"]
    result = {}
    for issuer, prior in baseline.items():
        baseline_rows = {row["target_id"]: row for row in prior["predictions"]}
        parent_maps = [
            {row["target_id"]: row for row in parent[issuer]["predictions"]}
            for parent in parent_predictions
        ]
        rows = []
        for target, baseline_row in baseline_rows.items():
            x = D(str(baseline_row["predicted_value"]))
            parent_values = [D(str(mapping[target]["predicted_value"]))
                             for mapping in parent_maps]
            y = sum(parent_values) / D(len(parent_values))
            facts = revisions[issuer][target]
            coverage, novelty, _ = _evidence_summary(facts)
            novelty_share = novelty / coverage if coverage else D(0)
            centers = [median(D(str(item)) for item in draws)
                       for draws in companies[issuer][target]["families"].values()]
            center = median(centers)
            delta = D(facts["fresh_point"]) - D(facts["shown_point"])
            product = delta * (center - x)
            eligible = coverage >= D(spec["minimum_coverage"])
            if family == "agreement_center_blend" and eligible and product > 0:
                y = (D(1) - alpha) * y + alpha * center
            elif family == "disagreement_center_blend" and eligible and product < 0:
                y = (D(1) - alpha) * y + alpha * center
            elif (family == "low_novelty_baseline_shrink" and eligible
                  and novelty_share < D("0.25")):
                y = (D(1) - alpha) * y + alpha * x
            elif family == "compatible_parent_center_blend" and eligible:
                y = (D(1) - alpha) * y + alpha * center
            rows.append({"target_id": target, "predicted_value": format(y, "f")})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level2, level4, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level4 = Path(level4).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level4 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(SELECTED_LEVEL4)
            or prior["prediction_champion_id"] != "advisor330-l2-child-00"
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-four plateau required")
    level4_manifest_sha = hashlib.sha256((level4 / "manifest.json").read_bytes()).hexdigest()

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
    parent_cache = {
        node_id: json.loads((level4 / "candidates" / f"{node_id}.json").read_text())
        for node_id in SELECTED_LEVEL4
    }

    specs = level5_specs()
    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL5_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level4_manifest_sha256": level4_manifest_sha,
        "incumbent": {"node_id": "advisor330-l2-child-00", "mean": "3.32"},
        "selected_level4_parents": list(SELECTED_LEVEL4),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        parents = [parent_cache[node_id] for node_id in spec["parent_ids"]]
        predictions = apply_blend(panel, baseline, revisions, parents, spec)
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, incumbent_scores, scores,
                               root_predictions, incumbent_predictions, predictions)
        evidence_binding = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL5_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({
                "parents": spec["parent_ids"], "alpha": spec["changed_value"],
                "family": spec["mechanism_family"],
            }),
            "candidate": candidate_binding,
            "score": score,
            "evaluation_scope": "reused_panel_discovery",
            "api_calls": 0,
            "cost_nano_usd": 0,
            "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate_binding,
                         "evidence": evidence_binding, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    memory_binding = _write(output, "memory/shared-memory-level6.json", {
        "schema": LEVEL5_SCHEMA,
        "stage": "selected_only_memory",
        "incumbent": "advisor330-l2-child-00",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"],
            "parent_ids": row["parent_ids"],
            "mechanism_family": row["mechanism_family"],
            "lesson": (f"{row['name']} changed incumbent mean by "
                       f"{row['score']['delta_mean_vs_incumbent']}"),
            "decision": ("advance_discovery_branch"
                         if D(row["score"]["delta_mean_vs_incumbent"]) > 0
                         else "retain_for_diagnosis"),
            "evidence": row["evidence"],
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    improves = D(best["score"]["mean"]) > INCUMBENT_MEAN
    result = {
        "schema": LEVEL5_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level4_manifest_sha256": level4_manifest_sha,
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
        "schema": LEVEL5_SCHEMA,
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
    parser.add_argument("--level4", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level4,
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

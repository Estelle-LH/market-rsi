"""Run a 16-child forecast-family-anchor Discovery level from the frozen 3.32 parent."""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import _select, _write, digest, tolerance


LEVEL13_SCHEMA = "advisor330_discovery_level13_v1"
BLEND = D("0.5")
INDIVIDUAL = (
    ("origin_anchor", "original"),
    ("origin_anchor", "public_observations"),
    ("document_view_anchor", "annual-view-only-1796103819635"),
    ("document_view_anchor", "quarterly-outlook-1796102098170"),
    ("document_view_anchor", "h-target-tables-1796101312494"),
    ("external_model_anchor", "gcp-forecast-1796113313974"),
    ("research_variant_anchor", "r-combined-1796085930343"),
    ("research_variant_anchor", "r-evidence-trial-1796078535939"),
    ("research_variant_anchor", "r-period-bridge-1796080685655-v2"),
    ("research_variant_anchor", "r-valid-tools-1796083824077"),
)
GROUPS = {
    "all_family_median": None,
    "non_original_median": "non_original",
    "document_views_median": (
        "annual-view-only-1796103819635", "quarterly-outlook-1796102098170",
        "h-target-tables-1796101312494",
    ),
    "research_variants_median": (
        "r-combined-1796085930343", "r-evidence-trial-1796078535939",
        "r-period-bridge-1796080685655-v2", "r-valid-tools-1796083824077",
    ),
    "source_guided_median": (
        "public_observations", "h-target-tables-1796101312494",
        "gcp-forecast-1796113313974",
    ),
    "origin_public_median": ("original", "public_observations"),
}
GROUP_FAMILIES = {
    "all_family_median": "robust_cross_family_anchor",
    "non_original_median": "robust_cross_family_anchor",
    "document_views_median": "document_view_anchor",
    "research_variants_median": "robust_cross_family_anchor",
    "source_guided_median": "external_model_anchor",
    "origin_public_median": "origin_anchor",
}


def level13_specs():
    anchors = list(INDIVIDUAL) + [(GROUP_FAMILIES[name], name) for name in GROUPS]
    rows = [{
        "node_id": f"advisor330-l13-child-{index:02d}",
        "name": f"bounded-{anchor}",
        "mechanism_family": family,
        "parent_ids": ["advisor330-l2-child-00"],
        "anchor": anchor,
        "blend": format(BLEND, "f"),
        "maximum_move_in_target_tolerances": "1",
        "hypothesis": f"A bounded move toward {anchor} improves calibration beyond 3.32.",
    } for index, (family, anchor) in enumerate(anchors)]
    counts = Counter(row["mechanism_family"] for row in rows)
    if len(rows) != 16 or len({digest(row) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-thirteen recipes required")
    if len(counts) < 4 or max(counts.values()) > 4:
        raise AssertionError("Post-plateau mechanism diversity required")
    return rows


def _family_centers(target):
    centers = {}
    for name, draws in target["families"].items():
        if not isinstance(draws, list) or not draws:
            raise ValueError("Every forecast family requires at least one finite draw")
        values = [D(str(value)) for value in draws]
        if any(not value.is_finite() for value in values):
            raise ValueError("Forecast families require finite draws")
        centers[name] = median(values)
    return centers


def anchor_value(target, anchor):
    centers = _family_centers(target)
    if anchor in centers:
        return centers[anchor]
    if anchor not in GROUPS:
        raise ValueError("Unknown anchor")
    group = GROUPS[anchor]
    if group is None:
        selected = list(centers.values())
    elif group == "non_original":
        selected = [value for name, value in centers.items() if name != "original"]
    else:
        missing = set(group) - set(centers)
        if missing:
            raise ValueError(f"Missing forecast families: {sorted(missing)}")
        selected = [centers[name] for name in group]
    return median(selected)


def apply_anchor_policy(companies, incumbent, spec):
    if companies.keys() != incumbent.keys():
        raise ValueError("Issuer identifiers differ")
    result = {}
    for issuer, record in incumbent.items():
        rows = []
        if {row["target_id"] for row in record["predictions"]} != set(companies[issuer]):
            raise ValueError(f"Target identifiers differ for {issuer}")
        for row in record["predictions"]:
            target_id = row["target_id"]
            target = companies[issuer][target_id]
            current = D(str(row["predicted_value"]))
            anchor = anchor_value(target, spec["anchor"])
            radius = tolerance(current, target["kind"])
            raw = BLEND * (anchor - current)
            move = max(-radius, min(radius, raw))
            rows.append({"target_id": target_id, "predicted_value": format(current + move, "f")})
        result[issuer] = {"predictions": rows}
    return result


def _score_summary(parent_scores, scores, parent_predictions, predictions):
    counts = Counter("higher" if scores[key] > parent_scores[key]
                     else "lower" if scores[key] < parent_scores[key] else "tied"
                     for key in scores)
    points = sum(scores.values())
    parent_points = sum(parent_scores.values())
    changed = 0
    for issuer, record in parent_predictions.items():
        values = {row["target_id"]: row["predicted_value"]
                  for row in predictions[issuer]["predictions"]}
        changed += sum(row["predicted_value"] != values[row["target_id"]]
                       for row in record["predictions"])
    return {
        "points": str(points),
        "mean": str(points / D(25)),
        "delta_points_vs_parent": str(points - parent_points),
        "delta_mean_vs_parent": str((points - parent_points) / D(25)),
        "changed_targets_vs_parent": changed,
        "companies": {key: counts.get(key, 0) for key in ("higher", "lower", "tied")},
    }


def _proposal_matches(proposal, specs):
    expected = [(row["node_id"], row["mechanism_family"], row["anchor"]) for row in specs]
    actual = [(row["node_id"], row["mechanism_family"], row["anchor"])
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, level2, proposal_path, output, source_commit):
    package, bundle, level2 = map(lambda path: Path(path).resolve(), (package, bundle, level2))
    proposal_path, output = Path(proposal_path).resolve(), Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    level2_result = json.loads((level2 / "result.json").read_text())
    if (level2_result["prediction_champion_id"] != "advisor330-l2-child-00"
            or level2_result["best_score"]["mean"] != "3.32"):
        raise ValueError("Exact frozen 3.32 parent required")
    parent_path = level2 / next(
        row["candidate"]["path"] for row in level2_result["outcomes"]
        if row["node_id"] == "advisor330-l2-child-00"
    )
    incumbent = json.loads(parent_path.read_text())
    specs = level13_specs()
    proposal = json.loads(proposal_path.read_text())
    _proposal_matches(proposal, specs)

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        parent_scores = coauthor.scores(bundle, incumbent)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32"):
        raise ValueError("Expected verified 3.32 parent")

    pre_score = {
        "schema": LEVEL13_SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": "advisor330-l2-child-00@3.32",
        "children": specs,
        "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    pre_score_binding = _write(output, "pre-score-lock.json", pre_score)
    outcomes = []
    for spec in specs:
        predictions = apply_anchor_policy(panel, incumbent, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, incumbent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL13_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "anchor": spec["anchor"],
            "candidate": candidate,
            "score": score,
            "evaluation_scope": "reused_panel_discovery",
            "api_calls": 0,
            "cost_nano_usd": 0,
            "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level14.json", {
        "schema": LEVEL13_SCHEMA,
        "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"],
            "mechanism_family": row["mechanism_family"],
            "anchor": row["anchor"],
            "score": row["score"],
            "decision": ("advance_discovery_branch"
                         if D(row["score"]["mean"]) > D("3.32") else "retain_for_diagnosis"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL13_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "pre_score_lock": pre_score_binding,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": champion,
        "shared_memory": memory,
        "outcomes": outcomes,
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": LEVEL13_SCHEMA,
        "stage": "manifest",
        "files": [{"path": name, "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--level2", required=True)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.level2, args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()

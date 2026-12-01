"""Run sparse forecast-family/search agreement Discovery from the frozen 3.32 parent."""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _select, _write, digest, tolerance
from earnings_advisor330_level13 import anchor_value


LEVEL14_SCHEMA = "advisor330_discovery_level14_v1"
ANCHORS = ("original", "public_observations", "document_views_median", "research_variants_median")
OPERATIONS = (
    "search_agreement_nudge", "anchor_agreement_nudge",
    "disagreement_revert", "consensus_nudge",
)


def level14_specs():
    rows = []
    for operation in OPERATIONS:
        for anchor in ANCHORS:
            rows.append({
                "node_id": f"advisor330-l14-child-{len(rows):02d}",
                "name": f"sparse-{operation}-{anchor}",
                "mechanism_family": operation,
                "parent_ids": ["advisor330-l2-child-00", "advisor330-level13-family-anchor"],
                "anchor": anchor,
                "maximum_changed_targets_per_company": 1,
                "hypothesis": f"Sparse {operation} using {anchor} improves the frozen 3.32 parent.",
            })
    counts = Counter(row["mechanism_family"] for row in rows)
    if len(rows) != 16 or len({digest(row) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-fourteen recipes required")
    if len(counts) != 4 or set(counts.values()) != {4}:
        raise AssertionError("Four balanced mechanism families required")
    return rows


def _sign(value):
    return D(1) if value > 0 else D(-1) if value < 0 else D(0)


def apply_sparse_policy(companies, root, incumbent, revisions, spec):
    if not (companies.keys() == root.keys() == incumbent.keys() == revisions.keys()):
        raise ValueError("Issuer identifiers differ")
    result = {}
    for issuer, record in incumbent.items():
        root_values = {row["target_id"]: D(str(row["predicted_value"]))
                       for row in root[issuer]["predictions"]}
        current_values = {row["target_id"]: D(str(row["predicted_value"]))
                          for row in record["predictions"]}
        if set(current_values) != set(companies[issuer]) or set(current_values) != set(revisions[issuer]):
            raise ValueError(f"Target identifiers differ for {issuer}")
        candidates = []
        for target_id, current in current_values.items():
            target = companies[issuer][target_id]
            anchor = anchor_value(target, spec["anchor"])
            all_anchor = anchor_value(target, "all_family_median")
            search = D(str(revisions[issuer][target_id]["fresh_point"])) - D(
                str(revisions[issuer][target_id]["shown_point"])
            )
            anchor_delta = anchor - current
            all_delta = all_anchor - current
            radius = tolerance(current, target["kind"])
            if radius <= 0:
                raise ValueError("Positive target tolerance required")
            agreement = _sign(search) != 0 and _sign(search) == _sign(anchor_delta)
            disagreement = _sign(search) != 0 and _sign(anchor_delta) != 0 and _sign(search) != _sign(anchor_delta)
            consensus = agreement and _sign(search) == _sign(all_delta)
            eligible = {
                "search_agreement_nudge": agreement,
                "anchor_agreement_nudge": agreement,
                "disagreement_revert": disagreement and current != root_values[target_id],
                "consensus_nudge": consensus,
            }[spec["mechanism_family"]]
            if eligible:
                strength = (abs(search) + abs(anchor_delta)) / radius
                candidates.append((strength, target_id, search, anchor_delta, radius))
        chosen = max(candidates, default=None, key=lambda row: (row[0], row[1]))
        rows = []
        for target_id, current in current_values.items():
            value = current
            if chosen and target_id == chosen[1]:
                _, _, search, anchor_delta, radius = chosen
                operation = spec["mechanism_family"]
                if operation == "disagreement_revert":
                    value = root_values[target_id]
                else:
                    raw = (search if operation == "search_agreement_nudge" else
                           anchor_delta if operation == "anchor_agreement_nudge" else
                           (search + anchor_delta) / D(2)) * D("0.25")
                    limit = radius * D("0.5")
                    value = current + max(-limit, min(limit, raw))
            rows.append({"target_id": target_id, "predicted_value": format(value, "f")})
        result[issuer] = {"predictions": rows}
    return result


def _score_summary(parent_scores, scores, parent_predictions, predictions):
    counts = Counter("higher" if scores[key] > parent_scores[key]
                     else "lower" if scores[key] < parent_scores[key] else "tied"
                     for key in scores)
    points, parent_points = sum(scores.values()), sum(parent_scores.values())
    changed = 0
    for issuer, record in parent_predictions.items():
        values = {row["target_id"]: row["predicted_value"] for row in predictions[issuer]["predictions"]}
        changed += sum(row["predicted_value"] != values[row["target_id"]] for row in record["predictions"])
    return {
        "points": str(points), "mean": str(points / D(25)),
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


def run(package, bundle, level2, level13, proposal_path, output, source_commit):
    package, bundle, level2, level13 = map(
        lambda path: Path(path).resolve(), (package, bundle, level2, level13))
    proposal_path, output = Path(proposal_path).resolve(), Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    if json.loads((level13 / "result.json").read_text())["prediction_champion_id"] != "advisor330-l2-child-00":
        raise ValueError("Level thirteen must retain the frozen parent")
    level2_result = json.loads((level2 / "result.json").read_text())
    incumbent_path = level2 / next(row["candidate"]["path"] for row in level2_result["outcomes"]
                                   if row["node_id"] == "advisor330-l2-child-00")
    incumbent = json.loads(incumbent_path.read_text())
    specs = level14_specs()
    proposal = json.loads(proposal_path.read_text())
    _proposal_matches(proposal, specs)

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        root = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        parent_scores = coauthor.scores(bundle, incumbent)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32"):
        raise ValueError("Expected verified 3.32 parent")
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL14_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": "advisor330-l2-child-00@3.32", "children": specs,
        "evaluation_scope": "reused_panel_discovery", "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_sparse_policy(panel, root, incumbent, revisions, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, incumbent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL14_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "anchor": spec["anchor"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})
    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level15.json", {
        "schema": LEVEL14_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{"node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
                     "anchor": row["anchor"], "score": row["score"]} for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL14_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score, "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16, "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"], "best_score": best["score"],
        "prediction_champion_id": champion, "shared_memory": memory, "outcomes": outcomes,
        "evaluation_scope": "reused_panel_discovery", "confirmation_claim": False,
        "api_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {"schema": LEVEL14_SCHEMA, "stage": "manifest",
        "files": [{"path": name, "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()} for name in files]})
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "level2", "level13", "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.level2, args.level13, args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()

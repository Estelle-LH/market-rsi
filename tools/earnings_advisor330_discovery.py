"""Run a zero-provider-call 16-child Discovery around the advisor's 3.30 rule.

The fixed panel is reused data.  Results are Discovery evidence only and must
not be labelled confirmation.  The tool reads the private scorer through the
advisor package but never emits QA bodies or ground-truth values.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath
import platform
from statistics import median
import sys


SCHEMA = "advisor330_discovery_v1"
ROOT_POLICY = {
    "gain_scale": "1",
    "prior_buffer": "1",
    "cap_multiplier": "2",
    "minimum_novelty_share": "0",
    "agreement_gate": False,
}
VARIANTS = (
    ("gain-scale-050", "gain_scale", "0.5", "revision_trust"),
    ("gain-scale-075", "gain_scale", "0.75", "revision_trust"),
    ("gain-scale-125", "gain_scale", "1.25", "revision_trust"),
    ("gain-scale-150", "gain_scale", "1.5", "revision_trust"),
    ("prior-buffer-050", "prior_buffer", "0.5", "evidence_shrinkage"),
    ("prior-buffer-075", "prior_buffer", "0.75", "evidence_shrinkage"),
    ("prior-buffer-150", "prior_buffer", "1.5", "evidence_shrinkage"),
    ("prior-buffer-200", "prior_buffer", "2", "evidence_shrinkage"),
    ("cap-multiplier-100", "cap_multiplier", "1", "revision_cap"),
    ("cap-multiplier-150", "cap_multiplier", "1.5", "revision_cap"),
    ("cap-multiplier-250", "cap_multiplier", "2.5", "revision_cap"),
    ("cap-multiplier-300", "cap_multiplier", "3", "revision_cap"),
    ("novelty-floor-005", "minimum_novelty_share", "0.05", "evidence_quality"),
    ("novelty-floor-010", "minimum_novelty_share", "0.10", "evidence_quality"),
    ("novelty-floor-025", "minimum_novelty_share", "0.25", "evidence_quality"),
    ("direction-agreement", "agreement_gate", True, "direction_gate"),
)
FIXED_RADII = {"percentage": D(".5"), "ratio": D(".05"), "bps": D(25)}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def tolerance(amount, kind):
    if kind in FIXED_RADII:
        return FIXED_RADII[kind]
    return abs(amount) * D(".05") if amount else D(".05")


def variant_specs():
    rows = []
    for index, (name, field, value, family) in enumerate(VARIANTS):
        policy = deepcopy(ROOT_POLICY)
        policy[field] = value
        rows.append({
            "node_id": f"advisor330-child-{index:02d}",
            "name": name,
            "mechanism_family": family,
            "changed_field": field,
            "changed_value": value,
            "policy": policy,
            "hypothesis": _hypothesis(field, value),
            "support_observation": "Reused-panel mean strictly exceeds 3.30.",
            "refute_observation": "Reused-panel mean does not strictly exceed 3.30.",
        })
    if len(rows) != 16:
        raise AssertionError("Invalid variant shape")
    if len({digest(row["policy"]) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct policies required")
    for row in rows:
        changed = [key for key in ROOT_POLICY if row["policy"][key] != ROOT_POLICY[key]]
        if changed != [row["changed_field"]]:
            raise AssertionError("Every child must change exactly one policy field")
    return rows


def _hypothesis(field, value):
    messages = {
        "gain_scale": f"Scaling evidence-driven revisions by {value} improves calibration.",
        "prior_buffer": f"Using prior-evidence buffer {value} improves shrinkage.",
        "cap_multiplier": f"Using revision cap multiplier {value} improves robust correction.",
        "minimum_novelty_share": f"Requiring novelty share {value} filters weak revisions.",
        "agreement_gate": "Requiring agreement with the family-center direction avoids harmful revisions.",
    }
    return messages[field]


def apply_policy(companies, baseline, revisions, policy):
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
            gain = D(0)
            if coverage and facts["original_forecast"]:
                novelty_share = novelty / coverage
                if novelty_share >= D(str(policy["minimum_novelty_share"])):
                    denominator = coverage + D(str(policy["prior_buffer"])) * max(weights)
                    gain = D(str(policy["gain_scale"])) * novelty / denominator
            inputs = companies[issuer][target]
            centers = [median(D(str(value)) for value in draws)
                       for draws in inputs["families"].values()]
            center = median(centers)
            dispersion = median(abs(value - center) for value in centers)
            limit = D(str(policy["cap_multiplier"])) * max(
                dispersion, tolerance(x, inputs["kind"]))
            delta = D(facts["fresh_point"]) - D(facts["shown_point"])
            if policy["agreement_gate"] and delta * (center - x) <= 0:
                gain = D(0)
            amount = x + gain * max(-limit, min(limit, delta))
            rows.append({"target_id": target, "predicted_value": format(amount, "f")})
        result[issuer] = {"predictions": rows}
    return result


def _safe_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or relative in {"", "."}:
        raise ValueError("Output paths must stay below the run directory")
    return Path(root).joinpath(*path.parts)


def _write(root, relative, value):
    path = _safe_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = canonical(value) + b"\n"
    path.write_bytes(body)
    return {"path": relative, "sha256": hashlib.sha256(body).hexdigest()}


def _changed_targets(left, right):
    changed = 0
    for issuer in left:
        values = {row["target_id"]: row["predicted_value"]
                  for row in right[issuer]["predictions"]}
        changed += sum(row["predicted_value"] != values[row["target_id"]]
                       for row in left[issuer]["predictions"])
    return changed


def _score_summary(root_scores, scores, root_predictions, predictions):
    counts = Counter("higher" if scores[key] > root_scores[key]
                     else "lower" if scores[key] < root_scores[key] else "tied"
                     for key in scores)
    points = sum(scores.values())
    return {
        "points": str(points),
        "mean": str(points / D(25)),
        "delta_points_vs_root": str(points - sum(root_scores.values())),
        "delta_mean_vs_root": str((points - sum(root_scores.values())) / D(25)),
        "changed_targets_vs_root": _changed_targets(root_predictions, predictions),
        "companies": {key: counts.get(key, 0) for key in ("higher", "lower", "tied")},
    }


def _select(rows):
    ranked = sorted(rows, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    selected = []
    families = set()
    if ranked:
        selected.append(ranked[0])
        families.add(ranked[0]["mechanism_family"])
    for row in ranked[1:]:
        if len(selected) == 3:
            break
        if row["mechanism_family"] not in families:
            selected.append(row)
            families.add(row["mechanism_family"])
    for row in ranked:
        if len(selected) == 3:
            break
        if row not in selected:
            selected.append(row)
    return selected


def run(package, bundle, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        baseline_scores = coauthor.scores(bundle, baseline)
        root_scores = coauthor.scores(bundle, root_predictions)
    finally:
        sys.path.pop(0)
    baseline_mean = sum(baseline_scores.values()) / D(25)
    root_mean = sum(root_scores.values()) / D(25)
    if baseline_mean != D("3.24") or root_mean != D("3.30"):
        raise ValueError("Expected verified 3.24 baseline and 3.30 root")

    specs = variant_specs()
    prescore = {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "root_mean": "3.30",
        "baseline_mean": "3.24",
        "root_policy": ROOT_POLICY,
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    prescore_binding = _write(output, "pre-score-lock.json", prescore)

    outcomes = []
    for spec in specs:
        predictions = apply_policy(panel, baseline, revisions, spec["policy"])
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, scores, root_predictions, predictions)
        evidence = {
            "schema": SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "policy_sha256": digest(spec["policy"]),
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
            "mechanism_family": row["mechanism_family"],
            "lesson": (f"{row['name']} improved reused-panel mean by {delta}."
                       if delta > 0 else
                       f"{row['name']} did not improve the 3.30 reused-panel root."),
            "decision": "advance_discovery_branch" if delta > 0 else "retain_for_diagnosis",
            "evidence": row["evidence"],
        })
    memory = {
        "schema": SCHEMA,
        "stage": "selected_only_memory",
        "root": "advisor330-root",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": lessons,
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    }
    memory_binding = _write(output, "memory/shared-memory-level2.json", memory)
    result = {
        "schema": SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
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
                                                  "changed_field", "changed_value", "candidate",
                                                  "evidence", "score")}
                     for row in outcomes],
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    result_binding = _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    manifest = {
        "schema": SCHEMA,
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
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.output, args.source_commit)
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

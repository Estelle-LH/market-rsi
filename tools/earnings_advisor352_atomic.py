"""Run one 16-child atomic Discovery level from the frozen 3.52 parent.

Each child changes exactly one target for one company.  The replacement is the
median of independent public forecast-family centers.  Candidate selection is
limited to non-perfect companies on the reused 25-company development panel;
the separate additional panel is never opened.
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

from earnings_advisor330_discovery import _score_summary, _select, _write, canonical


SCHEMA = "advisor352_atomic_discovery_v1"
ADVISOR_CHANGED_COMPANY = "CIK0000352991"
FIXED_RADII = {"percentage": D(".5"), "ratio": D(".05"), "bps": D(25)}


def read(path):
    return json.loads(Path(path).read_bytes())


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tolerance(value, kind):
    if kind in FIXED_RADII:
        return FIXED_RADII[kind]
    return max(abs(value) * D(".05"), D(".05"))


def family_consensus(target):
    centers = [median(D(str(value)) for value in values)
               for values in target["families"].values() if values]
    if len(centers) < 3:
        raise ValueError("At least three forecast families are required")
    center = median(centers)
    dispersion = median(abs(value - center) for value in centers)
    return center, dispersion, len(centers)


def prediction_map(panel):
    return {
        cik: {row["target_id"]: D(str(row["predicted_value"]))
              for row in record["predictions"]}
        for cik, record in panel.items()
    }


def atomic_specs(companies, parent, parent_scores, packets):
    """Choose sixteen explicit company-target hypotheses before child scoring."""
    values = prediction_map(parent)
    company_rows = []
    for cik in sorted(parent):
        if cik == ADVISOR_CHANGED_COMPANY or parent_scores[cik] >= D(5):
            continue
        target_rows = []
        for target_id, current in values[cik].items():
            target = companies[cik][target_id]
            center, dispersion, families = family_consensus(target)
            scale = max(tolerance(current, target["kind"]), dispersion)
            target_rows.append({
                "target_id": target_id,
                "current": current,
                "candidate": center,
                "family_count": families,
                "normalized_disagreement": abs(center - current) / scale,
                "title": packets[cik][target_id]["standard"]["title"],
                "kind": target["kind"],
            })
        best = min(target_rows, key=lambda row: (
            -row["normalized_disagreement"], row["target_id"]))
        company_rows.append((parent_scores[cik], -best["normalized_disagreement"], cik, best))
    chosen = sorted(company_rows)[:16]
    if len(chosen) != 16:
        raise ValueError("Exactly sixteen eligible non-perfect companies are required")
    specs = []
    for index, (_, _, cik, row) in enumerate(chosen):
        specs.append({
            "node_id": f"advisor352-atomic-child-{index:02d}",
            "name": f"{cik}-{row['target_id']}-family-consensus",
            "mechanism_family": "cross_family_consensus",
            "company_id": cik,
            "target_id": row["target_id"],
            "target_title": row["title"],
            "target_kind": row["kind"],
            "parent_value": format(row["current"], "f"),
            "candidate_value": format(row["candidate"], "f"),
            "family_count": row["family_count"],
            "normalized_disagreement": format(row["normalized_disagreement"], "f"),
            "hypothesis": (
                f"For {cik} {row['target_id']} ({row['title']}), the frozen 3.52 "
                "forecast is far from the median of independent public forecast "
                "families; replacing only this target may repair a local calibration error."
            ),
            "support_observation": "The changed company's development score increases.",
            "refute_observation": "The changed company's development score does not increase.",
        })
    if len({(row["company_id"], row["target_id"]) for row in specs}) != 16:
        raise AssertionError("Every atomic hypothesis must be distinct")
    return specs


def apply_atomic(parent, spec):
    result = deepcopy(parent)
    changed = 0
    for row in result[spec["company_id"]]["predictions"]:
        if row["target_id"] == spec["target_id"]:
            if str(row["predicted_value"]) != spec["candidate_value"]:
                row["predicted_value"] = spec["candidate_value"]
                changed += 1
    if changed != 1:
        raise ValueError("An atomic child must change exactly one prediction")
    return result


def run(package, advisor352, bundle, output, source_commit):
    package = Path(package).resolve()
    advisor352 = Path(advisor352).resolve()
    bundle = Path(bundle).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    published_path = advisor352 / "published.json"
    fixed_path = package / "fixed-inputs.json"
    packets_path = package / "filing-packets.json"
    parent = read(published_path)["installments"]
    fixed = read(fixed_path)["companies"]
    packets = read(packets_path)
    if (len(parent) != 25 or len(fixed) != 25
            or set(parent) != set(fixed) or set(parent) != set(packets)):
        raise ValueError("Expected one exact 25-company development panel")

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
    finally:
        sys.path.pop(0)
    parent_points = sum(parent_scores.values())
    if parent_points != D(88) or parent_points / D(25) != D("3.52"):
        raise ValueError("Expected verified 3.52 parent")

    specs = atomic_specs(fixed, parent, parent_scores, packets)
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "evaluation_scope": "reused_panel_discovery",
        "parent": {
            "points": "88.0", "mean": "3.52",
            "predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
            "published_file_sha256": sha256(published_path),
        },
        "inputs": {
            "fixed_inputs_sha256": sha256(fixed_path),
            "filing_packets_sha256": sha256(packets_path),
        },
        "selection_rule": (
            "Sixteen lowest-scoring non-perfect companies, excluding the company "
            "already changed by the advisor; one target per company chosen by the "
            "largest tolerance-normalized disagreement with the median family center."
        ),
        "children": specs,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    outcomes = []
    for spec in specs:
        predictions = apply_atomic(parent, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        company_outcome = (
            "higher" if scores[spec["company_id"]] > parent_scores[spec["company_id"]]
            else "lower" if scores[spec["company_id"]] < parent_scores[spec["company_id"]]
            else "tied"
        )
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "company_id": spec["company_id"],
            "target_id": spec["target_id"],
            "candidate": candidate,
            "score": score,
            "changed_company_outcome": company_outcome,
            "evaluation_scope": "reused_panel_discovery",
            "private_truth_emitted": False,
            "additional_panel_opened": False,
            "provider_calls": 0,
            "cost_nano_usd": 0,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence,
                         "score": score, "changed_company_outcome": company_outcome})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    improved = D(best["score"]["mean"]) > D("3.52")
    memory = _write(output, "memory/shared-memory-level1.json", {
        "schema": SCHEMA,
        "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"],
            "company_id": row["company_id"],
            "target_id": row["target_id"],
            "target_title": row["target_title"],
            "hypothesis": row["hypothesis"],
            "changed_company_outcome": row["changed_company_outcome"],
            "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.52")
                         else "stop_exact_atomic_recipe"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"name": "advisor352-installments", "points": "88.0", "mean": "3.52"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improved else "advisor352-installments",
        "shared_memory": memory,
        "outcomes": outcomes,
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": SCHEMA,
        "stage": "manifest",
        "files": [{"path": name, "sha256": sha256(output / name)} for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "advisor352", "bundle", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.advisor352, args.bundle,
                 args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "provider_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()

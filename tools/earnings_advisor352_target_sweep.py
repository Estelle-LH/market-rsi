"""Predeclare and score a development-only sweep of atomic public-family values.

This is a localization diagnostic, not a prediction candidate or confirmation.
It enumerates values already present as public forecast-family centers for all
125 development targets, freezes that enumeration, then measures which target
families warrant a concrete filing-based follow-up.  It never opens the
additional 125-target panel and never emits private answers.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import _write, canonical
from earnings_advisor352_atomic import apply_atomic, prediction_map, read, sha256


SCHEMA = "advisor352_atomic_target_sweep_v1"


def sweep_specs(companies, parent, packets):
    values = prediction_map(parent)
    specs = []
    for cik in sorted(parent):
        for target_id in sorted(values[cik]):
            current = values[cik][target_id]
            families = companies[cik][target_id]["families"]
            sources = defaultdict(list)
            centers = []
            for family, draws in sorted(families.items()):
                if not draws:
                    continue
                center = median(D(str(value)) for value in draws)
                centers.append(center)
                sources[center].append(family)
            consensus = median(centers)
            sources[consensus].append("median_of_family_centers")
            for value in sorted(sources):
                if value == current:
                    continue
                index = len(specs)
                specs.append({
                    "node_id": f"advisor352-sweep-{index:04d}",
                    "mechanism_family": "public_family_center_localization",
                    "company_id": cik,
                    "target_id": target_id,
                    "target_title": packets[cik][target_id]["standard"]["title"],
                    "parent_value": format(current, "f"),
                    "candidate_value": format(value, "f"),
                    "source_families": sorted(sources[value]),
                })
    if not specs or len({(s["company_id"], s["target_id"], s["candidate_value"])
                         for s in specs}) != len(specs):
        raise AssertionError("Sweep specifications must be nonempty and unique")
    return specs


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
    companies = read(fixed_path)["companies"]
    packets = read(packets_path)
    specs = sweep_specs(companies, parent, packets)
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "published_file_sha256": sha256(published_path),
        "fixed_inputs_sha256": sha256(fixed_path),
        "filing_packets_sha256": sha256(packets_path),
        "candidate_count": len(specs),
        "children": specs,
        "purpose": "localize concrete filing-based follow-ups; not select a final predictor",
        "evaluation_scope": "reused_panel_discovery_diagnostic",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        if sum(parent_scores.values()) != D(88):
            raise ValueError("Expected exact 88-point parent")
        observations = []
        for spec in specs:
            candidate = apply_atomic(parent, spec)
            scores = coauthor.scores(bundle, candidate)
            delta = sum(scores.values()) - D(88)
            company_delta = scores[spec["company_id"]] - parent_scores[spec["company_id"]]
            observations.append({
                **spec,
                "candidate_predictions_sha256": hashlib.sha256(canonical(candidate)).hexdigest(),
                "delta_points": format(delta, "f"),
                "delta_mean": format(delta / D(25), "f"),
                "changed_company_outcome": (
                    "higher" if company_delta > 0 else "lower" if company_delta < 0 else "tied"),
            })
    finally:
        sys.path.pop(0)

    grouped = defaultdict(list)
    for row in observations:
        grouped[(row["company_id"], row["target_id"])].append(row)
    targets = []
    for (cik, target_id), rows in grouped.items():
        ranked = sorted(rows, key=lambda row: (-D(row["delta_points"]), row["candidate_value"]))
        outcomes = Counter(row["changed_company_outcome"] for row in rows)
        improving = [row for row in rows if D(row["delta_points"]) > 0]
        targets.append({
            "company_id": cik,
            "target_id": target_id,
            "target_title": ranked[0]["target_title"],
            "values_tested": len(rows),
            "best_delta_points": ranked[0]["delta_points"],
            "best_candidate_value": ranked[0]["candidate_value"],
            "best_source_families": ranked[0]["source_families"],
            "improving_values": len(improving),
            "outcomes": {key: outcomes.get(key, 0) for key in ("higher", "lower", "tied")},
        })
    targets.sort(key=lambda row: (
        -D(row["best_delta_points"]), -row["improving_values"],
        row["company_id"], row["target_id"]))
    result = {
        "schema": SCHEMA,
        "stage": "diagnostic_complete",
        "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"points": "88.0", "mean": "3.52"},
        "candidate_values_evaluated": len(observations),
        "targets_covered": len(targets),
        "companies_covered": len({row["company_id"] for row in targets}),
        "targets_with_any_improvement": sum(D(row["best_delta_points"]) > 0 for row in targets),
        "top_followups": targets[:16],
        "target_summaries": targets,
        "observations": observations,
        "evaluation_scope": "reused_panel_discovery_diagnostic",
        "candidate_claim": False,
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
        "candidate_values_evaluated", "targets_covered", "companies_covered",
        "targets_with_any_improvement", "top_followups", "provider_calls",
        "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()

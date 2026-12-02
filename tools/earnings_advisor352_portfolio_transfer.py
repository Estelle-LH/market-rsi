"""Measure the three atomic 3.60 corrections across archived development portfolios."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import _write, canonical
from earnings_advisor352_atomic import read, sha256


SCHEMA = "advisor352_portfolio_transfer_v1"


def corrections(parent, combined):
    rows = []
    for cik in sorted(parent):
        left = {row["target_id"]: str(row["predicted_value"])
                for row in parent[cik]["predictions"]}
        right = {row["target_id"]: str(row["predicted_value"])
                 for row in combined[cik]["predictions"]}
        for target_id in sorted(left):
            if left[target_id] != right[target_id]:
                rows.append({"company_id": cik, "target_id": target_id,
                             "parent_value": left[target_id], "candidate_value": right[target_id]})
    if len(rows) != 3 or len({row["company_id"] for row in rows}) != 3:
        raise ValueError("Exact three-company combined correction required")
    return rows


def apply_corrections(portfolio, rows):
    result = deepcopy(portfolio)
    for correction in rows:
        matches = [row for row in result[correction["company_id"]]["predictions"]
                   if row["target_id"] == correction["target_id"]]
        if len(matches) != 1:
            raise ValueError("Missing target in transfer portfolio")
        matches[0]["predicted_value"] = correction["candidate_value"]
    return result


def run(package, bundle, advisor352, combined_path, archive_root, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    advisor352 = Path(advisor352).resolve()
    combined_path = Path(combined_path).resolve()
    archive_root = Path(archive_root).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(advisor352 / "published.json")["installments"]
    combined = read(combined_path)
    changes = corrections(parent, combined)
    paths = sorted(archive_root.glob("round18-advisor330-level*-2026120*/candidates/*.json"))
    if len(paths) != 320:
        raise ValueError("Expected exact 320 archived level candidates")
    unique = {}
    memberships = defaultdict(list)
    for path in paths:
        portfolio = read(path)
        if len(portfolio) != 25 or any(len(row.get("predictions", [])) != 5
                                       for row in portfolio.values()):
            raise ValueError("Invalid archived portfolio shape")
        digest = hashlib.sha256(canonical(portfolio)).hexdigest()
        unique.setdefault(digest, portfolio)
        memberships[digest].append(path.relative_to(archive_root).as_posix())

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "parent_file_sha256": sha256(advisor352 / "published.json"),
        "combined_candidate_sha256": sha256(combined_path),
        "corrections": changes, "archived_files": len(paths),
        "unique_portfolios": len(unique),
        "evaluation_scope": "same_panel_archived_portfolio_transfer",
        "additional_panel_opened": False, "provider_calls": 0, "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        outcomes = []
        for digest, portfolio in sorted(unique.items()):
            revised = apply_corrections(portfolio, changes)
            before = sum(coauthor.scores(bundle, portfolio).values())
            after = sum(coauthor.scores(bundle, revised).values())
            outcomes.append({
                "portfolio_sha256": digest,
                "members": memberships[digest],
                "before_points": format(before, "f"),
                "after_points": format(after, "f"),
                "delta_points": format(after - before, "f"),
            })
    finally:
        sys.path.pop(0)

    deltas = [D(row["delta_points"]) for row in outcomes]
    signs = Counter("improved" if value > 0 else "worse" if value < 0 else "tied"
                    for value in deltas)
    result = {
        "schema": SCHEMA, "stage": "transfer_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score, "corrections": changes,
        "archived_files": len(paths), "unique_portfolios": len(outcomes),
        "outcomes": outcomes,
        "summary": {
            "improved": signs.get("improved", 0), "tied": signs.get("tied", 0),
            "worse": signs.get("worse", 0),
            "minimum_delta_points": format(min(deltas), "f"),
            "median_delta_points": format(median(deltas), "f"),
            "maximum_delta_points": format(max(deltas), "f"),
            "mean_delta_points": format(sum(deltas) / D(len(deltas)), "f"),
        },
        "interpretation": (
            "Starting-portfolio robustness on one reused evaluation panel; this is not "
            "a new company set, historical-label backtest, or heldout confirmation."
        ),
        "evaluation_scope": "same_panel_archived_portfolio_transfer",
        "confirmation_claim": False, "additional_panel_opened": False,
        "provider_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {"schema": SCHEMA, "stage": "manifest",
        "files": [{"path": name, "sha256": sha256(output / name)} for name in files]})
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "advisor352", "combined_path",
                 "archive_root", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.advisor352, args.combined_path,
                 args.archive_root, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "archived_files", "unique_portfolios", "summary", "provider_calls",
        "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()

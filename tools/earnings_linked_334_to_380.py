#!/usr/bin/env python3
"""Verify the packaged advisor-to-local Discovery trajectory from 3.34 to 3.80."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predictions(panel: dict[str, Any]) -> dict[tuple[str, str], str]:
    result = {}
    for company, value in panel.items():
        rows = value.get("predictions")
        if not isinstance(rows, list) or len(rows) != 5:
            raise ValueError("Expected a five-target company panel")
        for row in rows:
            key = (company, row["target_id"])
            if key in result:
                raise ValueError("Duplicate company target")
            result[key] = str(row["predicted_value"])
    if len(result) != 125:
        raise ValueError("Expected the exact 125-target panel")
    return result


def difference_count(parent: dict[str, Any], child: dict[str, Any]) -> int:
    before, after = predictions(parent), predictions(child)
    if set(before) != set(after):
        raise ValueError("Parent and child panels differ")
    return sum(before[key] != after[key] for key in before)


def run(package: Path, chain_path: Path, artifact_root: Path) -> dict[str, Any]:
    earlier_readme = package / "prior/prior/earlier/README.md"
    prior_prior_readme = package / "prior/prior/README.md"
    prior_readme = package / "prior/README.md"
    top_readme = package / "README.md"
    for path in (earlier_readme, prior_prior_readme, prior_readme, top_readme):
        if not path.is_file():
            raise ValueError("Advisor archive is incomplete")

    earlier_text = earlier_readme.read_text(encoding="utf-8")
    if "3.34 → 3.36 → 3.40" not in earlier_text:
        raise ValueError("Archived 3.34 to 3.40 stage description differs")

    r342 = read(package / "prior/prior/result.json")
    r344 = read(package / "prior/result.json")
    r352 = read(package / "result.json")
    if (r342.get("direct") != 3.42
            or r344.get("published_means", {}).get("change") != 3.44
            or r352.get("starting_points") != 86
            or r352.get("points", {}).get("installments") != 88.0
            or r352.get("selected") != "installments"):
        raise ValueError("Advisor score receipts differ")

    published = read(package / "published.json")
    parent352 = published.get("installments")
    if not isinstance(parent352, dict):
        raise ValueError("Frozen 3.52 portfolio is missing")

    chain = read(chain_path)
    nodes = chain.get("nodes")
    if (chain.get("schema") != "advisor352_candidate_chain_v1"
            or not isinstance(nodes, list) or len(nodes) != 5
            or [row.get("mean") for row in nodes]
            != ["3.70", "3.72", "3.74", "3.78", "3.80"]):
        raise ValueError("Expected exact 3.70 to 3.80 candidate chain")
    panels = []
    for node in nodes:
        path = artifact_root / node["path"]
        if file_digest(path) != node["file_sha256"]:
            raise ValueError("Frozen chain file hash differs")
        panels.append(read(path))

    if difference_count(parent352, panels[0]) != 8:
        raise ValueError("Expected eight-target 3.52 to 3.70 integration handoff")
    one_target_links = [difference_count(panels[index - 1], panels[index])
                        for index in range(1, len(panels))]
    if one_target_links != [1, 1, 1, 1]:
        raise ValueError("Expected four one-target links after 3.70")

    return {
        "schema": "earnings_linked_334_to_380_receipt_v1",
        "status": "VERIFIED",
        "evaluation_scope": "reused_discovery_panel",
        "stages": [
            {"parent": "3.34", "child": "3.36", "mechanism": "archived_current_opinion", "attribution": "documented"},
            {"parent": "3.36", "child": "3.40", "mechanism": "remaining_quarter_division_forecast", "attribution": "documented"},
            {"parent": "3.40", "child": "3.42", "mechanism": "ezcorp_loan_inventory_direct_estimate", "attribution": "score_receipt_verified"},
            {"parent": "3.42", "child": "3.44", "mechanism": "lvpai_expense_accrual_reconciliation", "attribution": "score_receipt_verified"},
            {"parent": "3.44", "child": "3.52", "mechanism": "advanced_oxygen_equal_installment", "attribution": "score_receipt_verified"},
            {"parent": "3.52", "child": "3.70", "mechanism": "eight_target_integration_block", "changed_targets": 8, "attribution": "batch_only"},
            {"parent": "3.70", "child": "3.72", "mechanism": "latest_increment_cumulative_bridge", "changed_targets": 1, "attribution": "exact"},
            {"parent": "3.72", "child": "3.74", "mechanism": "complete_cash_financing_cost_components", "changed_targets": 1, "attribution": "exact"},
            {"parent": "3.74", "child": "3.78", "mechanism": "segment_gross_profit_seasonal_ratio", "changed_targets": 1, "attribution": "exact"},
            {"parent": "3.78", "child": "3.80", "mechanism": "same_business_latest_period_cumulative_bridge", "changed_targets": 1, "attribution": "exact"}
        ],
        "origin_boundary": {
            "score": "3.34",
            "status": "SUPPLIED_INCUMBENT_ORIGIN_UNRESOLVED",
            "linked_to_3_00_lineage": False
        },
        "bindings": {
            "earlier_readme_sha256": file_digest(earlier_readme),
            "advisor_342_result_sha256": file_digest(package / "prior/prior/result.json"),
            "advisor_344_result_sha256": file_digest(package / "prior/result.json"),
            "advisor_352_result_sha256": file_digest(package / "result.json"),
            "advisor_352_candidate_sha256": digest(parent352),
            "candidate_chain_sha256": file_digest(chain_path),
            "final_380_candidate_sha256": digest(panels[-1])
        },
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "heldout_opened": False,
        "confirmation_claim": False
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--chain", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.package.resolve(), args.chain.resolve(),
                 args.artifact_root.resolve())
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


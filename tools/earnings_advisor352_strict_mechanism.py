"""Build the strict historically auditable branch from the 3.64 discovery."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_strict_mechanism_v1"
REVERT_KEYS = [
    ("CIK0000854775", "T002", "350", "no_same_definition_history"),
    ("CIK0000936528", "T005", "125000000", "no_deterministic_backtest_rule"),
    ("CIK0000849146", "T004", "21800", "insufficient_quarterly_history"),
]


def exact_observation(sweep, company_id, target_id, candidate_value):
    rows = [row for row in sweep["observations"]
            if row["company_id"] == company_id
            and row["target_id"] == target_id
            and row["candidate_value"] == candidate_value]
    if len(rows) != 1:
        raise ValueError("Expected one exact frozen observation")
    return rows[0]


def run(package, bundle, parent_path, sweep_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    parent_path = Path(parent_path).resolve()
    sweep_path = Path(sweep_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(parent_path)
    sweep = read(sweep_path)
    if sweep["additional_panel_opened"] or sweep["candidate_claim"]:
        raise ValueError("Requires the frozen development-only localization sweep")

    visible = bundle / "private/evaluation-inputs/visible"
    wafd_files = [
        ("CIK0000936528/filings/10-Q_2022-01-31_0000936528-22-000042.md", "principal repayments and maturities of $170,847,000"),
        ("CIK0000936528/filings/10-Q_2023-02-03_0000936528-23-000052.md", "maturities of $100,340,000"),
        ("CIK0000936528/filings/10-Q_2024-01-31_0000936528-24-000037.md", "principal repayments and maturities of $64,120,000"),
        ("CIK0000936528/filings/10-Q_2025-02-04_0000936528-25-000040.md", "principal repayments and maturities of $114,882,000"),
    ]
    life_files = [
        ("CIK0000849146/filings/10-Q_2025-11-04_0001628280-25-048792.md", "| Protandim^®^ product line | $22057 | $24198 |"),
        ("CIK0000849146/filings/10-K_2025-09-04_0000849146-25-000068.md", "| Protandim^®^ product line | $95328 | 41.7% | $104135 | 52.0% |"),
    ]
    evidence = []
    for relative, fragment in wafd_files + life_files:
        path = visible / relative
        if fragment not in path.read_text():
            raise ValueError(f"Expected public evidence missing from {path.name}")
        evidence.append({"path": str(path.relative_to(bundle)), "sha256": sha256(path)})

    strict = parent
    reverts = []
    for company_id, target_id, candidate_value, reason in REVERT_KEYS:
        observation = exact_observation(sweep, company_id, target_id, candidate_value)
        spec = {"company_id": company_id, "target_id": target_id,
                "candidate_value": observation["parent_value"]}
        strict = apply_atomic(strict, spec)
        reverts.append({
            "company_id": company_id, "target_id": target_id,
            "from_value": candidate_value, "to_value": observation["parent_value"],
            "reason": reason,
        })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        strict_scores = coauthor.scores(bundle, strict)
    finally:
        sys.path.pop(0)
    strict_score = _score_summary(parent_scores, strict_scores, parent, strict)
    if D(strict_score["points"]) != D("89") or D(strict_score["mean"]) != D("3.56"):
        raise ValueError("Unexpected strict mechanism score")
    candidate = _write(output, "candidates/strict-mechanism.json", strict)
    result = {
        "schema": SCHEMA,
        "stage": "strict_mechanism_complete",
        "source_commit": source_commit,
        "parent_score": {"points": str(sum(parent_scores.values())),
                         "mean": str(sum(parent_scores.values()) / D(25))},
        "strict_score": strict_score,
        "strict_candidate": candidate,
        "retained_mechanisms": [
            {"company_id": "CIK0000069633", "target_id": "T004", "value": "3300000",
             "capability": "scaled seasonal candidate with baseline comparison"},
            {"company_id": "CIK0000352991", "target_id": "T005", "value": "17200",
             "capability": "historically supported disagreement guard"},
        ],
        "reverts": reverts,
        "wafd_q1_history_usd": [170847000, 100340000, 64120000, 114882000],
        "lifevantage_available_history": {
            "quarterly_rows": 1,
            "latest_quarter_usd_thousands": 22057,
            "fiscal_2025_usd_thousands": 95328,
            "fiscal_2024_usd_thousands": 104135,
        },
        "evidence": evidence,
        "decision": "retain_3_64_as_discovery_champion_and_3_56_as_strict_mechanism_branch",
        "evaluation_scope": "reused_panel_discovery_plus_public_historical_gate",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "sweep_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.sweep_path,
                 args.output, args.source_commit)
    print(json.dumps({
        "strict_score": result["strict_score"],
        "retained_mechanisms": result["retained_mechanisms"],
        "reverts": result["reverts"],
        "decision": result["decision"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()

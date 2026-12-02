"""Run one predeclared, single-target development-panel experiment."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_locked_single_target_v1"


def run(package, bundle, parent_path, output, source_commit, company_id,
        target_id, candidate_value, mechanism, evidence_paths):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    parent_path = Path(parent_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    if len(source_commit) != 40:
        raise ValueError("Exact Source commit required")
    if not mechanism.strip():
        raise ValueError("A public mechanism statement is required")

    parent = read(parent_path)
    spec = {
        "company_id": company_id,
        "target_id": target_id,
        "candidate_value": str(candidate_value),
    }
    candidate = apply_atomic(parent, spec)
    evidence = []
    for path in evidence_paths:
        path = Path(path).resolve()
        evidence.append({"path": str(path), "sha256": sha256(path)})

    output.mkdir(parents=True, exist_ok=True)
    lock = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "company_id": company_id,
        "target_id": target_id,
        "candidate_value": str(candidate_value),
        "mechanism": mechanism,
        "evidence": evidence,
        "evaluation_scope": "reused_25_company_125_target_development_panel",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })
    candidate_binding = _write(output, "candidates/candidate.json", candidate)
    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        candidate_scores = coauthor.scores(bundle, candidate)
    finally:
        sys.path.pop(0)
    score = _score_summary(parent_scores, candidate_scores, parent, candidate)
    decision = "keep" if D(score["points"]) > sum(parent_scores.values()) else "revert"
    return _write(output, "result.json", {
        "schema": SCHEMA,
        "stage": "score_complete",
        "pre_score_lock": lock,
        "candidate": candidate_binding,
        "score": score,
        "decision": decision,
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "output", "source_commit",
                 "company_id", "target_id", "candidate_value", "mechanism"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    parser.add_argument("--evidence", action="append", default=[])
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.output,
                 args.source_commit, args.company_id, args.target_id,
                 args.candidate_value, args.mechanism, args.evidence)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build an auditable pre-evolution context from the frozen 3.00 baseline.

This tool does not claim to erase model weights or certify a historically
pristine evaluation panel.  It creates the strongest available context reset:
the exact source files bound by the 2026-10-19 baseline, parent predictions
without rewards, and empty research memory.  Later trajectory artifacts never
enter the materialized workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


BASELINE_SHA256 = "a9e0e9edaff186272bb0f36e9277ce868da7070cc7023080244a4902e66141c0"
SPLIT_SHA256 = "124f5ddf328675399633c34b0a0f81eebf2d592b95dc515591025982060b76c7"
CONFIG_SHA256 = "3842f94e4771730db8e324f5cf5a36ba7a7ecaa1691694b59e0ebd5726c62e67"
SOURCE_COMMIT = "8918aad4dc4d2e1bcbeb63d13b9196082c356b6b"
MODEL = "gpt-6.1-sol"
CIK = re.compile(r"CIK[0-9]{10}")


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_bound(path: Path, expected: str) -> tuple[dict, bytes]:
    path = path.resolve()
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Regular input required: {path.name}")
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"Object input required: {path.name}")
    return value, raw


def git_bytes(repository: Path, commit: str, relative: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{commit}:{relative}"], cwd=repository,
        check=True, capture_output=True)
    return result.stdout


def write_new(path: Path, raw: bytes) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if fd is not None:
            os.close(fd)
    return {"path": str(path.resolve()), "sha256": digest(raw)}


def json_new(path: Path, value: object) -> dict:
    return write_new(path, json.dumps(
        value, indent=2, sort_keys=True, ensure_ascii=False,
        allow_nan=False).encode() + b"\n")


def validate_inputs(baseline: dict, split: dict, config: dict) -> None:
    if (baseline.get("schema") != "edgar_training25_plain_baseline_summary_v1"
            or baseline.get("company_count") != 25
            or baseline.get("target_count") != 125
            or baseline.get("sum_points") != 75.0
            or baseline.get("company_equal_mean_out_of5") != 3.0):
        raise ValueError("Exact 25-company 3.00 baseline required")
    if (split.get("schema") != "edgar_retrospective_prospectively_sealed_split_v1"
            or split.get("source_commit") != SOURCE_COMMIT
            or split.get("historical_isolation_certified") is not False
            or split.get("heldout_contents_opened_now") is not False
            or len(split.get("training", [])) != 25
            or len(split.get("heldout", [])) != 25):
        raise ValueError("Exact retrospectively sealed split required")
    if (config.get("schema") != "edgar_train25_plain_baseline_window_v1"
            or config.get("source_commit") != SOURCE_COMMIT
            or config.get("model") != MODEL
            or config.get("execution") != "plain_original_forecast_no_capacity_worker_no_recipe"
            or config.get("prepared_utc") != "2026-10-19T15:52:12.037489+00:00"):
        raise ValueError("Exact original baseline configuration required")
    rows = baseline.get("rows")
    if not isinstance(rows, list) or len(rows) != 25:
        raise ValueError("Baseline must contain 25 company rows")
    if [row.get("cik") for row in rows] != split["training"]:
        raise ValueError("Baseline companies differ from frozen training split")


def parent_without_rewards(baseline: dict) -> dict:
    companies = []
    targets = 0
    for row in baseline["rows"]:
        cik = row.get("cik")
        predictions = row.get("predictions")
        if not isinstance(cik, str) or CIK.fullmatch(cik) is None:
            raise ValueError("Invalid company identifier")
        if not isinstance(predictions, list) or len(predictions) != 5:
            raise ValueError("Every company needs five baseline predictions")
        clean = []
        for prediction in predictions:
            if (not isinstance(prediction, dict)
                    or set(prediction) != {"target_id", "predicted_value"}
                    or not isinstance(prediction["target_id"], str)
                    or not isinstance(prediction["predicted_value"], str)):
                raise ValueError("Unexpected baseline prediction shape")
            clean.append(dict(prediction))
        companies.append({"cik": cik, "predictions": clean})
        targets += len(clean)
    if targets != 125:
        raise ValueError("Expected exactly 125 predictions")
    return {
        "schema": "earnings_point_in_time_parent_v1",
        "origin": "2026-10-19 frozen plain fixed-model baseline",
        "score_visible_to_researcher": False,
        "companies": companies,
    }


def materialize_source(repository: Path, config: dict, destination: Path) -> dict:
    repository = repository.resolve()
    commit_type = subprocess.run(
        ["git", "cat-file", "-t", SOURCE_COMMIT], cwd=repository,
        check=True, capture_output=True, text=True).stdout.strip()
    if commit_type != "commit":
        raise ValueError("Frozen source commit is unavailable")
    result = {}
    bindings = config.get("source_bindings")
    if not isinstance(bindings, dict) or not bindings:
        raise ValueError("Original source bindings are missing")
    for relative in sorted(bindings):
        expected = bindings[relative].get("sha256")
        raw = git_bytes(repository, SOURCE_COMMIT, relative)
        if digest(raw) != expected:
            raise ValueError(f"Committed source differs from original binding: {relative}")
        result[relative] = write_new(destination / relative, raw)
    return result


def build(*, baseline_path: Path, split_path: Path, config_path: Path,
          source_repository: Path, output: Path) -> dict:
    output = output.resolve()
    if output.exists():
        raise ValueError("Output must be a new path")
    output.mkdir(parents=True, mode=0o700)
    try:
        baseline, _ = read_bound(baseline_path, BASELINE_SHA256)
        split, _ = read_bound(split_path, SPLIT_SHA256)
        config, _ = read_bound(config_path, CONFIG_SHA256)
        validate_inputs(baseline, split, config)

        source = materialize_source(source_repository, config, output / "source")
        parent = parent_without_rewards(baseline)
        parent_binding = json_new(output / "inputs" / "parent-predictions.json", parent)
        memory_binding = json_new(output / "inputs" / "empty-memory.json", {
            "schema": "earnings_point_in_time_empty_memory_v1",
            "facts": [], "hypotheses": [], "mechanisms": [], "prior_scores": []})

        boundary = {
            "schema": "earnings_point_in_time_boundary_v1",
            "as_of_utc": config["prepared_utc"],
            "source_commit": SOURCE_COMMIT,
            "model": MODEL,
            "serving_snapshot": split["baseline"]["serving_snapshot"],
            "research_context": {
                "parent_predictions": parent_binding,
                "memory": memory_binding,
                "score_or_reward_visible": False,
                "later_trajectory_visible": False,
                "advisor_packages_visible": False,
                "heldout_visible": False,
            },
            "tree_policy": {
                "children_per_level": 16,
                "retain_global": 3,
                "compatible_combinations": True,
                "sibling_memory_isolated": True,
            },
            "forbidden_inputs": [
                "target_scores", "public_feedback", "score.json", "QA",
                "heldout", "3.12_to_3.80_candidates", "advisor_packages",
                "later_mechanism_code", "evolution_trajectory", "research_logs",
            ],
            "historical_cleanliness": {
                "historical_isolation_certified": False,
                "known_adaptive_training_floor_count": len(split["known_adaptive_training_floor"]),
                "serving_snapshot_known": False,
                "true_historical_point_in_time_claim_allowed": False,
                "allowed_claim": "context-isolated counterfactual replay",
            },
        }
        boundary_binding = json_new(output / "POINT-IN-TIME-BOUNDARY.json", boundary)
        receipt = {
            "schema": "earnings_point_in_time_reset_receipt_v1",
            "status": "CONTEXT_RESET_COMPLETE",
            "classification": "historical_context_isolated_counterfactual",
            "source_files": source,
            "parent": parent_binding,
            "memory": memory_binding,
            "boundary": boundary_binding,
            "companies": 25,
            "targets": 125,
            "provider_calls": 0,
            "cost_nano_usd": 0,
            "heldout_opened": False,
            "later_research_artifacts_loaded": False,
            "true_historical_point_in_time": False,
            "remaining_requirements_for_true_prospective_test": [
                "a company/question panel with no prior adaptive exposure",
                "a pinned model serving snapshot with known provenance",
                "fresh model draws receiving only the sealed context",
                "children frozen before any reward is revealed",
            ],
        }
        receipt_binding = json_new(output / "receipt.json", receipt)
        return {**receipt, "receipt": receipt_binding}
    except BaseException:
        # Keep partial output for forensic inspection; never relabel it complete.
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--source-repository", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build(baseline_path=args.baseline, split_path=args.split,
                   config_path=args.config,
                   source_repository=args.source_repository,
                   output=args.output)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

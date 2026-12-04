#!/usr/bin/env python3
"""Hash-check and replay locally preserved advisor352 candidate scores."""

from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib
import json
from pathlib import Path
import sys


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_file(root: Path, binding: dict) -> dict:
    path = root / binding["path"]
    actual = sha256(path) if path.is_file() else None
    return {
        "path": binding["path"],
        "exists": path.is_file(),
        "expected_sha256": binding["sha256"],
        "actual_sha256": actual,
        "matches": actual == binding["sha256"],
    }


def replay(manifest_path: Path, artifact_root: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "earnings_reproduction_local_assets_v1":
        raise ValueError("unsupported local asset manifest")

    source_files = [verify_file(artifact_root, item) for item in manifest["source_artifacts"]]
    candidates = [verify_file(artifact_root, item) for item in manifest["score_replay"]]
    package = artifact_root / manifest["private_execution_inputs"]["advisor_package"]
    bundle = artifact_root / manifest["private_execution_inputs"]["scorer_bundle"]

    assets_ok = all(item["matches"] for item in source_files + candidates)
    inputs_ok = package.is_dir() and bundle.is_dir()
    score_results = []
    if assets_ok and inputs_ok:
        sys.path.insert(0, str(package))
        coauthor = importlib.import_module("coauthor")
        for expected in manifest["score_replay"]:
            candidate = json.loads((artifact_root / expected["path"]).read_text(encoding="utf-8"))
            scores = coauthor.scores(bundle, candidate)
            total = sum(scores.values())
            mean = total / Decimal(25)
            score_results.append({
                "id": expected["id"],
                "companies": len(scores),
                "points": str(total),
                "mean": str(mean),
                "points_match": str(total) == expected["expected_points"],
                "mean_match": str(mean) == expected["expected_mean"],
            })

    scores_ok = bool(score_results) and all(
        item["companies"] == 25 and item["points_match"] and item["mean_match"]
        for item in score_results
    )
    return {
        "schema": "earnings_local_score_replay_receipt_v1",
        "source_files": source_files,
        "candidate_files": candidates,
        "private_inputs_present": inputs_ok,
        "assets_ok": assets_ok,
        "score_results": score_results,
        "scores_ok": scores_ok,
        "local_score_replay_ready": assets_ok and inputs_ok and scores_ok,
        "public_checkout_self_contained": manifest["boundaries"]["public_checkout_self_contained"],
        "stepwise_3_52_to_3_70_attributed": manifest["boundaries"]["stepwise_3_52_to_3_70_attributed"],
        "scientific_claim": "development-panel replay only; heldout remains unopened",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = replay(args.manifest.resolve(), args.artifact_root.resolve())
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["local_score_replay_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

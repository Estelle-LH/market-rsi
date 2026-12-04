#!/usr/bin/env python3
"""Verify the public evidence ladder and optional private replay assets."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify(manifest_path: Path, repo_root: Path, legacy_archive: Path | None,
           external_packages: list[Path]) -> dict[str, Any]:
    manifest = load_json(manifest_path)
    if manifest.get("schema") != "earnings_reproduction_ladder_v1":
        raise ValueError("unsupported manifest schema")

    checked_in: list[dict[str, Any]] = []
    for binding in manifest["checked_in_bindings"]:
        path = repo_root / binding["path"]
        actual = sha256(path) if path.is_file() else None
        checked_in.append({
            "path": binding["path"],
            "exists": path.is_file(),
            "expected_sha256": binding["sha256"],
            "actual_sha256": actual,
            "matches": actual == binding["sha256"],
        })

    early_rounds: list[dict[str, Any]] = []
    if legacy_archive is not None:
        for expected in manifest["early_rounds"]:
            path = legacy_archive / f"TRAIN25-CLEAN-ROUND{expected['round']}-FINAL-COMPARISON.json"
            actual_hash = sha256(path) if path.is_file() else None
            data = load_json(path) if path.is_file() else {}
            comparison = data.get("comparison", {})
            actual_score = comparison.get("candidate_mean")
            actual_decision = comparison.get("decision")
            early_rounds.append({
                "round": expected["round"],
                "exists": path.is_file(),
                "hash_matches": actual_hash == expected["comparison_sha256"],
                "score_matches": actual_score == expected["score"],
                "decision_matches": actual_decision == expected["decision"],
                "actual_score": actual_score,
                "actual_decision": actual_decision,
            })

    expected_packages = {item["sha256"]: item for item in manifest["external_package_bindings"]}
    package_results: list[dict[str, Any]] = []
    for path in external_packages:
        actual = sha256(path) if path.is_file() else None
        expected = expected_packages.get(actual or "")
        package_results.append({
            "path": str(path),
            "exists": path.is_file(),
            "sha256": actual,
            "recognized_id": expected.get("id") if expected else None,
            "recognized": expected is not None,
        })

    checked_in_ok = bool(checked_in) and all(item["matches"] for item in checked_in)
    legacy_requested = legacy_archive is not None
    legacy_ok = legacy_requested and len(early_rounds) == 17 and all(
        item["exists"] and item["hash_matches"] and item["score_matches"] and item["decision_matches"]
        for item in early_rounds
    )
    recognized_package_ids = {item["recognized_id"] for item in package_results if item["recognized"]}
    packages_ok = {"advisor330", "advisor352"}.issubset(recognized_package_ids)
    known_full_recompute_gaps = manifest.get("known_full_recompute_gaps", [])

    return {
        "schema": "earnings_reproduction_ladder_verification_v1",
        "manifest": str(manifest_path),
        "checked_in_evidence": checked_in,
        "checked_in_evidence_ok": checked_in_ok,
        "legacy_rounds": early_rounds,
        "legacy_rounds_requested": legacy_requested,
        "legacy_rounds_ok": legacy_ok,
        "external_packages": package_results,
        "external_packages_ok": packages_ok,
        "evidence_replay_ready": checked_in_ok,
        "historical_early_round_replay_ready": checked_in_ok and legacy_ok,
        "declared_historical_assets_bound": checked_in_ok and legacy_ok and packages_ok,
        "known_full_recompute_gaps": known_full_recompute_gaps,
        "full_source_recompute_ready": (
            checked_in_ok and legacy_ok and packages_ok and not known_full_recompute_gaps
        ),
        "scientific_claim": "development-panel reproduction only; heldout remains unopened",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verify", nargs="?", default="verify")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--legacy-archive", type=Path)
    parser.add_argument("--external-package", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.manifest.resolve(),
        args.repo_root.resolve(),
        args.legacy_archive.resolve() if args.legacy_archive else None,
        [path.resolve() for path in args.external_package],
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["checked_in_evidence_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

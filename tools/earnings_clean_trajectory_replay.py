#!/usr/bin/env python3
"""Replay the clean 3.00-to-3.80 development trajectory without API calls."""

from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def command(args: list[str], cwd: Path, env: dict[str, str] | None = None) -> dict:
    process = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True)
    return {
        "exit_code": process.returncode,
        "stdout": process.stdout.strip(),
        "stderr_tail": process.stderr.strip().splitlines()[-1] if process.stderr.strip() else "",
    }


def parse_stdout_json(result: dict) -> dict:
    if result["exit_code"] != 0:
        raise RuntimeError(result["stderr_tail"] or "subprocess failed")
    return json.loads(result["stdout"])


def score_candidate(coauthor, bundle: Path, path: Path) -> dict:
    candidate = json.loads(path.read_text(encoding="utf-8"))
    scores = coauthor.scores(bundle, candidate)
    total = sum(scores.values())
    return {"companies": len(scores), "points": str(total), "mean": str(total / Decimal(25))}


def same_number(left, right) -> bool:
    return Decimal(str(left)) == Decimal(str(right))


def replay(plan_path: Path, repo_root: Path, legacy_archive: Path,
           artifact_root: Path, advisor352_zip: Path) -> dict:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("schema") != "earnings_clean_trajectory_replay_plan_v1":
        raise ValueError("unsupported replay plan")
    legacy_manifest = json.loads((repo_root / plan["legacy_manifest"]).read_text(encoding="utf-8"))

    baseline = json.loads((legacy_archive / plan["baseline_summary"]).read_text(encoding="utf-8"))
    early = []
    for expected in legacy_manifest["early_rounds"]:
        path = legacy_archive / f"TRAIN25-CLEAN-ROUND{expected['round']}-FINAL-COMPARISON.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        comparison = value["comparison"]
        early.append({
            "round": expected["round"],
            "mean": comparison["candidate_mean"],
            "decision": comparison["decision"],
            "hash_match": sha256(path) == expected["comparison_sha256"],
            "mean_match": comparison["candidate_mean"] == expected["score"],
            "replay_class": "HISTORICAL_AGGREGATE_REPLAY"
        })

    package = artifact_root / plan["advisor330"]["package"]
    bundle = artifact_root / plan["advisor330"]["bundle"]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(repo_root / "tools")
    with tempfile.TemporaryDirectory(prefix="earnings-clean-trajectory-") as temporary:
        temp = Path(temporary)

        regeneration = command(
            [sys.executable, "replay_and_score.py", "--bundle", str(bundle)], package
        )
        control_path = temp / "advisor330-control.json"
        apply_result = command(
            [sys.executable, "coauthor.py", "apply", "--baseline", "evidence-predictions.json",
             "--output", str(control_path)], package
        )
        fixed_control = command(
            [sys.executable, "coauthor.py", "score-ab", "--bundle", str(bundle),
             "--baseline", "evidence-predictions.json", "--candidate", str(control_path)], package
        )
        fixed_control_value = parse_stdout_json(fixed_control) if fixed_control["exit_code"] == 0 else None

        level1 = temp / "advisor330-level1"
        level2 = temp / "advisor330-level2"
        l1 = command([
            sys.executable, str(repo_root / "tools/earnings_advisor330_discovery.py"),
            "--package", str(package), "--bundle", str(bundle), "--output", str(level1),
            "--source-commit", plan["advisor330"]["level1_source_commit"]
        ], repo_root, env)
        l2 = command([
            sys.executable, str(repo_root / "tools/earnings_advisor330_level2.py"),
            "--package", str(package), "--bundle", str(bundle), "--level1", str(level1),
            "--output", str(level2), "--source-commit", plan["advisor330"]["level2_source_commit"]
        ], repo_root, env)

        if sha256(advisor352_zip) != plan["advisor352"]["expected_zip_sha256"]:
            raise ValueError("advisor352 ZIP hash mismatch")
        with zipfile.ZipFile(advisor352_zip) as archive:
            archive.extractall(temp / "advisor352")
        advisor352_dir = temp / "advisor352" / plan["advisor352"]["extracted_directory"]
        advisor352_out = temp / "advisor352-predictions.json"
        imported352 = command([
            sys.executable, "-B", "run.py", "--bundle", str(bundle), "--out", str(advisor352_out)
        ], advisor352_dir)

        sys.path.insert(0, str(package))
        sys.modules.pop("coauthor", None)
        coauthor = importlib.import_module("coauthor")
        chain = json.loads((artifact_root / plan["advisor352"]["candidate_chain"]).read_text(encoding="utf-8"))
        chain_scores = []
        for node in chain["nodes"]:
            path = artifact_root / node["path"]
            score = score_candidate(coauthor, bundle, path)
            chain_scores.append({
                "stage": node["stage"], "expected_mean": node["mean"], **score,
                "hash_match": sha256(path) == node["file_sha256"],
                "score_match": same_number(score["mean"], node["mean"])
            })
        strict = plan["advisor352"]["strict_final"]
        strict_path = artifact_root / strict["path"]
        strict_score = score_candidate(coauthor, bundle, strict_path)

    l1_value = parse_stdout_json(l1) if l1["exit_code"] == 0 else None
    l2_value = parse_stdout_json(l2) if l2["exit_code"] == 0 else None
    imported352_value = parse_stdout_json(imported352) if imported352["exit_code"] == 0 else None
    result = {
        "schema": "earnings_clean_trajectory_replay_receipt_v1",
        "baseline": {
            "mean": baseline["company_equal_mean_out_of5"],
            "points": baseline["sum_points"],
            "companies": baseline["company_count"],
            "replay_class": "HISTORICAL_AGGREGATE_REPLAY"
        },
        "early_rounds": early,
        "advisor330": {
            "root_regeneration": {
                "status": "PASS" if regeneration["exit_code"] == 0 else "FAIL",
                "exit_code": regeneration["exit_code"],
                "error": regeneration["stderr_tail"]
            },
            "fixed_control": fixed_control_value,
            "level1": l1_value,
            "level2": l2_value,
            "replay_class": "EXTERNAL_ROOT_FIXED_CONTROL_AND_TREE_RECOMPUTE"
        },
        "advisor352": {
            "root": imported352_value,
            "score_chain": chain_scores,
            "strict_final": {
                **strict_score,
                "expected_mean": strict["expected_mean"],
                "hash_match": sha256(strict_path) == strict["sha256"],
                "score_match": same_number(strict_score["mean"], strict["expected_mean"])
            },
            "replay_class": "EXTERNAL_ROOT_AND_FROZEN_CHAIN_RECOMPUTE"
        },
        "boundaries": plan["boundaries"],
        "provider_calls": 0,
        "cost_nano_usd": 0
    }
    result["checks"] = {
        "baseline_ok": str(result["baseline"]["mean"]) == "3.0",
        "early_rounds_ok": all(row["hash_match"] and row["mean_match"] for row in early),
        "advisor330_fixed_control_ok": fixed_control_value is not None and fixed_control_value["candidate_mean"] == 3.3,
        "advisor330_level2_ok": l2_value is not None and l2_value["best_score"]["mean"] == "3.32",
        "advisor352_root_ok": imported352_value is not None and imported352_value["mean"] == 3.52,
        "advisor352_chain_ok": all(row["hash_match"] and row["score_match"] for row in chain_scores),
        "strict_final_ok": result["advisor352"]["strict_final"]["hash_match"] and result["advisor352"]["strict_final"]["score_match"]
    }
    result["replay_ok"] = all(result["checks"].values())
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--legacy-archive", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--advisor352-zip", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = replay(args.plan.resolve(), args.repo_root.resolve(), args.legacy_archive.resolve(),
                    args.artifact_root.resolve(), args.advisor352_zip.resolve())
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["replay_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

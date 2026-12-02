"""Emit a points-only development headroom map without answer values.

The artifact is a search-priority aid, not an answer oracle: it retains only
issuer ID, target ID, and the public 0/0.5/1 award already exposed by the
development scorer.  Benchmark values and error distances are never emitted.
"""

from __future__ import annotations

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _write
from earnings_advisor352_atomic import read, sha256


SCHEMA = "advisor352_points_only_headroom_v1"


def project_points(score):
    rows = score.get("per_target")
    if not isinstance(rows, list) or len(rows) != 5:
        raise ValueError("Expected exactly five target awards")
    projected = []
    for row in rows:
        target_id = row.get("target_id")
        points = row.get("points_awarded")
        if target_id not in {f"T{index:03d}" for index in range(1, 6)}:
            raise ValueError("Unexpected target ID")
        if points not in (0, 0.5, 1, 0.0, 1.0):
            raise ValueError("Unexpected target award")
        projected.append({"target_id": target_id, "points_awarded": points})
    if len({row["target_id"] for row in projected}) != 5:
        raise ValueError("Target awards must be distinct")
    return sorted(projected, key=lambda row: row["target_id"])


def summarize(projected):
    flat = [row for rows in projected.values() for row in rows]
    counts = Counter(str(row["points_awarded"]) for row in flat)
    total = sum(row["points_awarded"] for row in flat)
    return {
        "companies": len(projected),
        "targets": len(flat),
        "points": total,
        "mean": total / len(projected),
        "award_counts": dict(sorted(counts.items())),
        "zero_award_targets": sum(row["points_awarded"] == 0 for row in flat),
        "half_award_targets": sum(row["points_awarded"] == 0.5 for row in flat),
        "full_award_targets": sum(row["points_awarded"] == 1 for row in flat),
    }


def run(package, bundle, parent_path, output, source_commit):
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

    parent = read(parent_path)
    sys.path.insert(0, str(package))
    try:
        import coauthor
        bindings = coauthor.read(coauthor.HERE / "private-scoring-bindings.json")
        loader = coauthor.checked(bundle, **coauthor._file_args(bindings["loader"]))
        spec = importlib.util.spec_from_file_location("round17_native", loader)
        native = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(native)
        scorer, _ = native.load_scorer(coauthor.checked(
            bundle, **coauthor._file_args(bindings["scorer"])))
        projected = {}
        for company_id, prediction in sorted(parent.items()):
            qa = json.loads(coauthor.checked(
                bundle, **coauthor._file_args(bindings["qa"][company_id])).read_bytes())
            score = scorer(predictions_payload=prediction, benchmark_qa_payload=qa)
            projected[company_id] = project_points(score)
    finally:
        sys.path.pop(0)

    summary = summarize(projected)
    if summary["companies"] != 25 or summary["targets"] != 125:
        raise ValueError("Expected complete 25-company development panel")
    output.mkdir(parents=True, exist_ok=True)
    return _write(output, "result.json", {
        "schema": SCHEMA,
        "stage": "points_only_headroom_complete",
        "source_commit": source_commit,
        "parent": {"path": str(parent_path), "sha256": sha256(parent_path)},
        "summary": summary,
        "target_awards": projected,
        "contents_excluded": [
            "benchmark_values", "absolute_errors", "relative_errors",
            "private_qa", "sealed_additional_panel",
        ],
        "decision_use": "prioritize mechanism research, never infer answer ranges",
        "evaluation_scope": "reused_25_company_125_target_development_panel",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.output,
                 args.source_commit)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

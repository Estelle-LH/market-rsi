"""Fail-closed coverage gate for advisor-3.30 independent confirmation.

The advisor package is only a valid predictor on a company when all four
predictor inputs contain that company.  This gate checks that condition before
the private scorer or QA is opened.  It deliberately does not construct,
impute, or substitute missing predictor inputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


SCHEMA = "advisor330_independent_confirmation_gate_v1"
REQUIRED_PACKAGE_FILES = (
    "fixed-inputs.json",
    "evidence-predictions.json",
    "search-revisions.json",
    "filing-packets.json",
    "filing-manifests.json",
)


def _read(path: Path):
    return json.loads(path.read_text())


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(package: Path, split: Path, plan: Path, source_archive: Path | None = None) -> dict:
    package = package.resolve()
    split = split.resolve()
    plan = plan.resolve()
    source_archive = source_archive.resolve() if source_archive else None
    frozen = _read(split)
    heldout = frozen.get("heldout")
    if not isinstance(heldout, list) or len(heldout) != 25 or len(set(heldout)) != 25:
        raise ValueError("Expected exactly 25 distinct heldout company IDs")
    expected_plan_sha = frozen.get("data_plan", {}).get("sha256")
    actual_plan_sha = _sha256(plan)
    if expected_plan_sha != actual_plan_sha:
        raise ValueError("Frozen split does not bind the supplied evaluation plan")

    planned = {row["cik"]: row for row in _read(plan).get("companies", [])}
    missing_plan = sorted(set(heldout) - set(planned))
    missing_visible_roots = sorted(
        cik for cik in heldout
        if cik in planned and not Path(planned[cik]["visible_root"]).is_dir()
    )

    package_coverage = {}
    package_bindings = {}
    for name in REQUIRED_PACKAGE_FILES:
        path = package / name
        if not path.is_file():
            package_coverage[name] = list(heldout)
            package_bindings[name] = None
            continue
        body = _read(path)
        companies = body.get("companies", body)
        if not isinstance(companies, dict):
            raise ValueError(f"{name} does not contain a company mapping")
        package_coverage[name] = sorted(set(heldout) - set(companies))
        package_bindings[name] = _sha256(path)

    missing_predictor_inputs = sorted({
        cik for missing in package_coverage.values() for cik in missing
    })
    ready = not (missing_plan or missing_visible_roots or missing_predictor_inputs)
    return {
        "schema": SCHEMA,
        "stage": "pre_private_score_coverage_gate",
        "status": "PASS" if ready else "BLOCKED_CANDIDATE_UNDEFINED_ON_CONFIRMATION_PANEL",
        "confirmation_ready": ready,
        "heldout_company_count": len(heldout),
        "heldout_company_ids_sha256": hashlib.sha256(
            json.dumps(heldout, separators=(",", ":")).encode()
        ).hexdigest(),
        "split": {"path": str(split), "sha256": _sha256(split)},
        "plan": {"path": str(plan), "sha256": actual_plan_sha},
        "package": {"path": str(package), "bindings": package_bindings},
        "source_archive": (
            {"path": str(source_archive), "sha256": _sha256(source_archive)}
            if source_archive else None
        ),
        "missing_plan_companies": missing_plan,
        "missing_visible_roots": missing_visible_roots,
        "missing_predictor_inputs_by_file": package_coverage,
        "missing_predictor_company_count": len(missing_predictor_inputs),
        "private_qa_content_read_by_gate": False,
        "private_scorer_invoked": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
        "scientific_interpretation": (
            "The frozen predictor is fully defined on the independent panel."
            if ready else
            "Scoring is prohibited because substituting or constructing the missing "
            "inputs after confirmation opening would change the frozen predictor."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--split", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--source-archive", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(args.package, args.split, args.plan, args.source_archive)
    body = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(body)
    print(body, end="")
    return 0 if result["confirmation_ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

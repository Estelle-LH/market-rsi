"""Build a reward-independent selective child from sealed fresh-evidence audits."""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path


SCHEMA = "earnings_fresh_evidence_gate_receipt_v1"
MIN_OPENED_ROWS = 2
MIN_DISTINCT_FILINGS = 2
MIN_WEIGHTED_NOVELTY_RATIO = Decimal("0.75")


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode()


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def file_digest(path):
    return digest_bytes(Path(path).read_bytes())


def _load(path):
    return json.loads(Path(path).read_bytes())


def _prediction_index(record, issuer):
    if not isinstance(record, dict) or set(record) != {"predictions"}:
        raise ValueError(f"Exact prediction record required for {issuer}")
    rows = record["predictions"]
    if not isinstance(rows, list) or len(rows) != 5:
        raise ValueError(f"Five prediction rows required for {issuer}")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"target_id", "predicted_value"}:
            raise ValueError(f"Exact prediction row required for {issuer}")
        target = row["target_id"]
        if not isinstance(target, str) or target in result:
            raise ValueError(f"Distinct target IDs required for {issuer}")
        try:
            value = Decimal(str(row["predicted_value"]))
        except (InvalidOperation, ValueError):
            raise ValueError(f"Finite prediction required for {issuer}/{target}") from None
        if not value.is_finite():
            raise ValueError(f"Finite prediction required for {issuer}/{target}")
        result[target] = row
    return result


def _features(facts, issuer, target):
    required = {"candidate_rows", "fresh_point", "shown_point", "original_forecast"}
    if not isinstance(facts, dict) or set(facts) != required:
        raise ValueError(f"Exact revision audit required for {issuer}/{target}")
    if type(facts["original_forecast"]) is not bool:
        raise ValueError(f"Forecast origin flag required for {issuer}/{target}")
    opened_rows = []
    coverage = Decimal(0)
    novelty = Decimal(0)
    filings = set()
    for row in facts["candidate_rows"]:
        required_row = {"opened", "previously_uncaptured", "row_id", "weight"}
        if not isinstance(row, dict) or set(row) != required_row:
            raise ValueError(f"Exact evidence row required for {issuer}/{target}")
        if type(row["opened"]) is not bool or not isinstance(row["row_id"], str):
            raise ValueError(f"Typed evidence row required for {issuer}/{target}")
        try:
            weight = Decimal(str(row["weight"]))
            missing = Decimal(str(row["previously_uncaptured"]))
        except (InvalidOperation, ValueError):
            raise ValueError(f"Decimal evidence values required for {issuer}/{target}") from None
        if weight <= 0 or not Decimal(0) <= missing <= Decimal(1):
            raise ValueError(f"Bounded evidence values required for {issuer}/{target}")
        if row["opened"]:
            opened_rows.append(row)
            coverage += weight
            novelty += weight * missing
            filings.add(row["row_id"].split("@", 1)[0])
    ratio = novelty / coverage if coverage else Decimal(0)
    eligible = (
        facts["original_forecast"]
        and len(opened_rows) >= MIN_OPENED_ROWS
        and len(filings) >= MIN_DISTINCT_FILINGS
        and ratio >= MIN_WEIGHTED_NOVELTY_RATIO
    )
    return {
        "opened_rows": len(opened_rows),
        "distinct_filings": len(filings),
        "weighted_novelty_ratio": format(ratio, "f"),
        "eligible": eligible,
    }


def build(parent, fresh, audits):
    if not isinstance(parent, dict) or parent.keys() != fresh.keys() or parent.keys() != audits.keys():
        raise ValueError("Issuer sets must match exactly")
    output = {}
    decisions = {}
    for issuer in parent:
        parent_rows = _prediction_index(parent[issuer], issuer)
        fresh_rows = _prediction_index(fresh[issuer], issuer)
        audit = audits[issuer]
        if not isinstance(audit, dict) or set(audit) != {"revisions", "search"}:
            raise ValueError(f"Exact audit required for {issuer}")
        if parent_rows.keys() != fresh_rows.keys() or parent_rows.keys() != audit["revisions"].keys():
            raise ValueError(f"Target sets must match for {issuer}")
        rows = []
        issuer_decisions = {}
        for target, parent_row in parent_rows.items():
            fresh_row = fresh_rows[target]
            features = _features(audit["revisions"][target], issuer, target)
            changed = str(fresh_row["predicted_value"]) != str(parent_row["predicted_value"])
            accepted = features["eligible"] and changed
            chosen = fresh_row if accepted else parent_row
            rows.append(dict(chosen))
            issuer_decisions[target] = dict(
                features,
                fresh_changed=changed,
                decision="ACCEPT_FRESH" if accepted else "RETAIN_PARENT",
            )
        output[issuer] = {"predictions": rows}
        decisions[issuer] = issuer_decisions
    return output, decisions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--fresh", required=True)
    parser.add_argument("--audits-root", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--receipt", required=True)
    args = parser.parse_args(argv)

    parent = _load(args.parent)
    fresh = _load(args.fresh)
    audit_root = Path(args.audits_root)
    audits = {}
    audit_hashes = {}
    for issuer in parent:
        path = audit_root / issuer / "audit.json"
        audits[issuer] = _load(path)
        audit_hashes[issuer] = file_digest(path)

    candidate, decisions = build(parent, fresh, audits)
    candidate_bytes = json.dumps(candidate, indent=2, sort_keys=True).encode() + b"\n"
    receipt = {
        "schema": SCHEMA,
        "policy": {
            "min_opened_rows": MIN_OPENED_ROWS,
            "min_distinct_filings": MIN_DISTINCT_FILINGS,
            "min_weighted_novelty_ratio": format(MIN_WEIGHTED_NOVELTY_RATIO, "f"),
            "reward_used": False,
        },
        "inputs": {
            "parent_sha256": file_digest(args.parent),
            "fresh_sha256": file_digest(args.fresh),
            "audit_sha256_by_issuer": audit_hashes,
        },
        "counts": {
            "issuers": len(candidate),
            "targets": sum(len(row["predictions"]) for row in candidate.values()),
            "fresh_changed": sum(
                item["fresh_changed"] for issuer in decisions.values() for item in issuer.values()
            ),
            "accepted_fresh": sum(
                item["decision"] == "ACCEPT_FRESH"
                for issuer in decisions.values() for item in issuer.values()
            ),
        },
        "candidate_sha256": digest_bytes(candidate_bytes),
        "decisions": decisions,
        "claim_boundary": "Public audit structure only; no target reward or heldout data is an input.",
    }
    output_path = Path(args.output)
    receipt_path = Path(args.receipt)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(candidate_bytes)
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: receipt[key] for key in ("schema", "counts", "candidate_sha256")}, sort_keys=True))


if __name__ == "__main__":
    main()

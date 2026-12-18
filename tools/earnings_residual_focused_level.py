#!/usr/bin/env python3
"""Freeze a residual-focused 16-child level from the exact 3.56 parent.

The builder receives only the identities of development-panel residual
company/target locations.  It never reads or records the advisor predictions
for those locations.  Each child therefore remains a public-evidence mechanism
rather than an answer transplant.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
from typing import Any


LEVEL = 11


def _child(index: int, family: str, rule: str, evidence: str,
           update: str, failure: str) -> dict[str, str]:
    return {
        "child_id": f"pit-l{LEVEL}-child-{index:02d}",
        "hypothesis": f"A narrowly scoped {family} rule can correct a residual forecast without changing unrelated targets.",
        "mechanism_family": family,
        "target_selection_rule": rule,
        "evidence_needed": evidence,
        "forecast_update_rule": update,
        "expected_failure_mode": failure,
    }


CHILDREN = (
    _child(0, "segment_lease_revenue_seasonal_bridge",
           "Update only CIK0000003545 T001, holding every other target fixed.",
           "Comparable Alico Land Management and Other Operations leasing revenue for the target quarter or the same fiscal quarter one year earlier plus an explicitly disclosed scope change.",
           "Use the exact same-scope target-quarter amount when disclosed; otherwise apply only an explicitly quantified acreage, lease, or asset-scope change to the prior-year same quarter.",
           "Segment scope or quarter is not comparable, or no quantified scope change is disclosed."),
    _child(1, "citrus_expense_component_reconciliation",
           "Update only CIK0000003545 T002, holding every other target fixed.",
           "A complete same-quarter table of Alico Citrus operating expense components with matching entity and period.",
           "Sum the complete disclosed operating-expense components in target units; abstain if the table is partial or mixes continuing and discontinued operations.",
           "The filing omits a component or uses a different segment or period definition."),
    _child(2, "quarter_from_cumulative_operating_cash_flow",
           "Update only CIK0000003545 T004, holding every other target fixed.",
           "Two same-fiscal-year cumulative statements of net cash used in operating activities ending at the target quarter and immediately preceding quarter.",
           "Subtract the earlier cumulative value from the later cumulative value, preserving sign and units, to obtain the target three-month cash flow.",
           "The cumulative periods, classifications, or units are not exactly compatible."),
    _child(3, "unfunded_commitment_contract_rollforward",
           "Update only CIK0000017313 T005, holding every other target fixed.",
           "The latest exact-date unfunded commitment disclosure or a complete rollforward of fundings, expirations, cancellations, and new commitments through the target date.",
           "Use the exact target-date disclosed balance; otherwise update the prior balance only when every rollforward component is explicitly quantified.",
           "One or more commitment movements are unquantified or the as-of dates do not align."),
    _child(4, "same_quarter_gross_margin_identity",
           "Update only CIK0000021076 T001, holding every other target fixed.",
           "Clorox same-quarter net sales and gross profit under the same consolidation scope.",
           "Compute 100 times gross profit divided by net sales and round only to the precision used by the target.",
           "Gross profit or sales is unavailable, adjusted, or defined for a different period."),
    _child(5, "same_quarter_furniture_margin_identity",
           "Update only CIK0000037472 T002, holding every other target fixed.",
           "Flexsteel same-quarter net sales and gross profit, or sales and cost of goods sold, under matching definitions.",
           "Compute gross margin as 100 times gross profit divided by net sales, deriving gross profit as sales minus cost of goods sold only when both are complete.",
           "The numerator and denominator do not share scope, period, or accounting basis."),
    _child(6, "equipment_revenue_margin_identity",
           "Update only CIK0000069633 T002, holding every other target fixed.",
           "NAPCO equipment revenue and equipment gross profit or equipment cost for the same target quarter.",
           "Compute the equipment-only margin from the complete same-quarter numerator and denominator; do not substitute consolidated margin.",
           "The filing provides only consolidated margin or incomplete equipment cost information."),
    _child(7, "first_quarter_operating_cash_flow_identity",
           "Update only CIK0000080420 T002, holding every other target fixed.",
           "Powell first-quarter fiscal-2026 cash-flow statement or an exact three-month cumulative operating-cash-flow disclosure.",
           "Use the exact net cash provided by operating activities for the first fiscal quarter in target units.",
           "Only annual, trailing, or differently classified cash-flow information is available."),
    _child(8, "nine_month_loan_origination_sum",
           "Update only CIK0000278166 T001, holding every other target fixed.",
           "Cavco consumer-loan originations for each of the three constituent quarters or a direct nine-month total with identical product scope.",
           "Use the direct nine-month value when available; otherwise sum the three non-overlapping quarterly amounts.",
           "Quarter coverage is incomplete or loan-product definitions change across periods."),
    _child(9, "six_month_capex_reconciliation",
           "Update only CIK0000310354 T003, holding every other target fixed.",
           "Standex cash expenditures for property, plant, and equipment for the six-month target period or both constituent quarters.",
           "Use the exact six-month cash outflow, preserving the requested sign; otherwise sum two complete non-overlapping quarterly cash outflows.",
           "The disclosure is additions rather than cash expenditures, or one quarter is missing."),
    _child(10, "regional_revenue_exact_segment",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "LifeVantage Asia/Pacific and Europe revenue for the exact target quarter from a geographic revenue table.",
           "Use the exact same-region same-quarter total, summing subregions only when their coverage is exhaustive and non-overlapping.",
           "The region definition differs or the disclosed subregions are incomplete."),
    _child(11, "pawn_merchandise_margin_identity",
           "Update only CIK0000876523 T003, holding every other target fixed.",
           "EZCORP U.S. Pawn merchandise sales and merchandise gross profit or cost of goods sold for the same quarter.",
           "Compute 100 times merchandise gross profit divided by merchandise sales using U.S. Pawn-only values.",
           "Only consolidated or retail-wide values are available, or scope is mixed with pawn fees."),
    _child(12, "twelve_month_obligation_schedule",
           "Update only CIK0000880807 T004, holding every other target fixed.",
           "American Superconductor remaining performance obligations and the explicitly quantified portion expected within twelve months as of the target date.",
           "Use the exact next-twelve-month amount; if only percentages are disclosed, multiply by the same-date total only when categories are exhaustive.",
           "Timing buckets are qualitative, overlap, or refer to a different as-of date."),
    _child(13, "selling_marketing_expense_reconciliation",
           "Update only CIK0000946581 T004, holding every other target fixed.",
           "Take-Two selling and marketing expense for the exact quarter, or a complete reconciliation from disclosed expense components.",
           "Use the direct quarterly amount; otherwise sum only exhaustive same-quarter selling and marketing components in target units.",
           "The filing combines marketing with an unreconciled broader operating-expense category."),
    _child(14, "operating_cash_flow_working_capital_bridge",
           "Update only CIK0000003545 T004, holding every other target fixed.",
           "A complete same-quarter indirect cash-flow reconciliation from net income through all noncash and working-capital adjustments.",
           "Reconstruct operating cash flow only when every bridge component is present and period-matched; otherwise abstain.",
           "The indirect reconciliation is cumulative, partial, or omits a working-capital component."),
    _child(15, "paired_margin_exact_identity",
           "For CIK0000021076 update only T001, and for CIK0000037472 update only T002, holding every other target fixed.",
           "Same-quarter gross-profit and sales pairs for Clorox and Flexsteel, evaluated independently for each issuer.",
           "For each issuer independently, compute 100 times same-quarter gross profit divided by same-quarter sales; abstain for an issuer whose pair is incomplete.",
           "Either issuer lacks a complete same-scope numerator and denominator."),
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def write_new(path: Path, value: Any) -> dict[str, str]:
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False,
                     allow_nan=False).encode() + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
    finally:
        if fd is not None:
            os.close(fd)
    return {"path": str(path.resolve()), "sha256": digest(raw)}


def candidate_map(candidate: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    if len(candidate) != 25:
        raise ValueError("Expected exact 25-company parent")
    result = {}
    for cik, record in candidate.items():
        rows = record.get("predictions")
        if not isinstance(rows, list) or len(rows) != 5:
            raise ValueError("Expected five parent predictions per company")
        result[cik] = deepcopy(rows)
    return result


def build(template_path: Path, parent_path: Path, output: Path) -> dict[str, Any]:
    if output.exists():
        raise ValueError("Output must be new")
    template = read(template_path)
    parent = read(parent_path)
    predictions = candidate_map(parent)
    companies = template.get("companies")
    if not isinstance(companies, list) or len(companies) != 25:
        raise ValueError("Template must contain the exact 25-company public packet")
    packet = deepcopy(template)
    packet["schema"] = f"earnings_point_in_time_level{LEVEL}_input_v1"
    packet["starting_point"] = "frozen parent plus residual company-target identities; advisor values excluded"
    packet["score_visible"] = False
    packet["residual_focus"] = {
        "selection": "company-target identities with positive one-target oracle-location diagnostic",
        "advisor_prediction_values_included": False,
        "heldout_opened": False,
    }
    for company in packet["companies"]:
        cik = company.get("cik")
        if cik not in predictions:
            raise ValueError("Template and parent company sets differ")
        company["parent_predictions"] = predictions[cik]
    children = {
        "schema": f"earnings_point_in_time_level{LEVEL}_children_v1",
        "children": list(CHILDREN),
        "batches": [],
        "proposal_author": "root_agent_residual_focused",
        "advisor_prediction_values_visible": False,
        "reward_visible_during_execution": False,
    }
    output.mkdir(parents=True, mode=0o700)
    input_binding = write_new(output / "input.json", packet)
    children_binding = write_new(output / "children.json", children)
    receipt = {
        "schema": "earnings_residual_focused_level_build_receipt_v1",
        "status": "FROZEN_BEFORE_EXECUTION_AND_SCORE",
        "level": LEVEL,
        "parent_candidate": {"path": str(parent_path.resolve()),
                             "sha256": digest(parent_path.read_bytes())},
        "template_input": {"path": str(template_path.resolve()),
                           "sha256": digest(template_path.read_bytes())},
        "input": input_binding,
        "children": children_binding,
        "child_count": len(CHILDREN),
        "unique_recipe_count": len({digest(canonical({
            key: row[key] for key in ("target_selection_rule", "evidence_needed",
                                      "forecast_update_rule")
        })) for row in CHILDREN}),
        "provider_calls": 0,
        "advisor_prediction_values_included": False,
        "heldout_opened": False,
        "claim_boundary": "development-residual-focused Discovery search; no unseen-company claim",
    }
    write_new(output / "receipt.json", receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template-input", type=Path, required=True)
    parser.add_argument("--parent-candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = build(args.template_input.resolve(), args.parent_candidate.resolve(),
                    args.output.resolve())
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

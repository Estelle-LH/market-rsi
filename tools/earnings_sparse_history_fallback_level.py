#!/usr/bin/env python3
"""Freeze 16 sparse-history fallback children from the exact 3.58 parent."""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from earnings_residual_focused_level import (
    candidate_map,
    canonical,
    digest,
    read,
    write_new,
)


LEVEL = 13


def _child(index: int, family: str, rule: str, evidence: str,
           update: str, failure: str) -> dict[str, str]:
    return {
        "child_id": f"pit-l{LEVEL}-child-{index:02d}",
        "hypothesis": f"The sparse-history fallback {family} can improve one residual target without changing unrelated targets.",
        "mechanism_family": family,
        "target_selection_rule": rule,
        "evidence_needed": evidence,
        "forecast_update_rule": update,
        "expected_failure_mode": failure,
    }


CHILDREN = (
    _child(0, "regional_revenue_latest_yoy",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "Prior-year target-quarter Asia/Pacific and Europe revenue and the latest comparable year-over-year regional growth rate available before the target quarter.",
           "Multiply the prior-year target-quarter regional revenue by one plus the latest comparable year-over-year regional growth rate. Clip growth to minus 25 through plus 25 percent.",
           "Region scope changes or a comparable latest year-over-year rate is unavailable."),
    _child(1, "regional_revenue_seasonal_naive",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "Prior-year target-quarter Asia/Pacific and Europe revenue under the same region definition.",
           "Carry the prior-year target-quarter regional revenue forward unchanged as a seasonal-naive forecast.",
           "Prior-year target-quarter regional revenue is unavailable or region scope changed."),
    _child(2, "regional_revenue_trimmed_mean_yoy",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "Prior-year target-quarter regional revenue and at least three recent comparable year-over-year regional growth rates.",
           "Apply the arithmetic mean of recent comparable year-over-year growth rates after dropping the single largest absolute rate. Clip the retained mean to minus 25 through plus 25 percent.",
           "Fewer than three comparable growth rates exist or the region definition changes."),
    _child(3, "regional_revenue_recent_two_median_yoy",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "Prior-year target-quarter regional revenue and the two latest comparable year-over-year regional growth rates.",
           "Apply the median of the two latest comparable year-over-year growth rates to the prior-year target-quarter amount, with growth clipped to minus 25 through plus 25 percent.",
           "Two comparable recent growth rates are unavailable."),
    _child(4, "clorox_latest_margin_carry",
           "Update only CIK0000021076 T001, holding every other target fixed.",
           "The latest reported pre-target Clorox quarterly gross margin on a comparable basis.",
           "Carry the latest reported comparable quarterly gross margin forward unchanged.",
           "The latest quarterly margin is unavailable or its accounting basis differs materially."),
    _child(5, "clorox_sparse_margin_mean",
           "Update only CIK0000021076 T001, holding every other target fixed.",
           "At least two reported pre-target Clorox quarterly gross margins on a comparable basis.",
           "Use the arithmetic mean of the two latest available comparable quarterly margins, even when one intervening quarter is missing.",
           "Fewer than two comparable quarterly margins are available."),
    _child(6, "flexsteel_latest_margin_carry",
           "Update only CIK0000037472 T002, holding every other target fixed.",
           "The latest reported pre-target Flexsteel quarterly gross margin.",
           "Carry the latest reported comparable quarterly gross margin forward unchanged.",
           "The latest quarterly gross margin cannot be computed on a comparable basis."),
    _child(7, "flexsteel_sparse_margin_mean",
           "Update only CIK0000037472 T002, holding every other target fixed.",
           "At least two reported pre-target Flexsteel quarterly gross margins.",
           "Use the arithmetic mean of the two latest available comparable quarterly margins, allowing a missing intervening quarter.",
           "Fewer than two comparable quarterly margins are available."),
    _child(8, "napco_latest_equipment_margin_carry",
           "Update only CIK0000069633 T002, holding every other target fixed.",
           "The latest reported pre-target NAPCO equipment-only gross margin.",
           "Carry the latest equipment-only gross margin forward unchanged; do not substitute consolidated margin.",
           "The latest equipment-only numerator and denominator are unavailable."),
    _child(9, "commitment_latest_balance_carry",
           "Update only CIK0000017313 T005, holding every other target fixed.",
           "The latest exact pre-target unfunded-commitment balance under the target definition.",
           "Carry the latest exact unfunded-commitment balance forward unchanged.",
           "The latest balance is unavailable or its definition changed."),
    _child(10, "loan_origination_half_year_annualization",
           "Update only CIK0000278166 T001, holding every other target fixed.",
           "Current first-six-month consumer-loan originations under the target product definition.",
           "Forecast nine-month originations as 1.5 times the current six-month total, equivalent to carrying the first-half quarterly average into the third quarter.",
           "The six-month total is unavailable or product scope is inconsistent."),
    _child(11, "capex_first_quarter_run_rate",
           "Update only CIK0000310354 T003, holding every other target fixed.",
           "Current first-quarter cash capital expenditures under the target definition.",
           "Forecast six-month cash capex as twice the current first-quarter amount, preserving the requested sign convention.",
           "First-quarter cash capex cannot be separated from noncash additions."),
    _child(12, "obligation_latest_balance_carry",
           "Update only CIK0000880807 T004, holding every other target fixed.",
           "The latest pre-target amount of performance obligations expected within twelve months.",
           "Carry the latest exact next-twelve-month obligation amount forward unchanged.",
           "The latest timing bucket is qualitative or differs from the target definition."),
    _child(13, "obligation_two_snapshot_mean",
           "Update only CIK0000880807 T004, holding every other target fixed.",
           "The two latest comparable pre-target amounts of performance obligations expected within twelve months.",
           "Use the arithmetic mean of the two latest comparable next-twelve-month obligation amounts.",
           "Two comparable exact amounts are unavailable."),
    _child(14, "selling_marketing_recent_expense_trend",
           "Update only CIK0000946581 T004, holding every other target fixed.",
           "At least two reported pre-target quarterly selling and marketing expense amounts on a comparable basis.",
           "Forecast the target expense as the latest amount plus one-half of the latest sequential change. Clip to zero and to plus or minus 25 percent of the latest amount.",
           "Two comparable quarterly expense amounts are unavailable or classification changed."),
    _child(15, "pawn_margin_latest_available_carry",
           "Update only CIK0000876523 T003, holding every other target fixed.",
           "The latest reported pre-target U.S. Pawn merchandise margin under a comparable definition.",
           "Carry the latest available U.S. Pawn merchandise margin forward unchanged; do not use consolidated retail margin.",
           "A U.S. Pawn merchandise-specific margin is unavailable."),
)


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
    packet["starting_point"] = "exact frozen 3.58 parent; sparse-history public fallbacks"
    packet["score_visible"] = False
    packet["residual_focus"] = {
        "selection": "mechanism variants chosen from prior public execution sufficiency failures",
        "advisor_prediction_values_included": False,
        "target_period_actuals_included": False,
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
        "proposal_author": "root_agent_sparse_history_fallback",
        "advisor_prediction_values_visible": False,
        "target_period_actuals_visible": False,
        "reward_visible_during_execution": False,
    }
    output.mkdir(parents=True, mode=0o700)
    input_binding = write_new(output / "input.json", packet)
    children_binding = write_new(output / "children.json", children)
    receipt = {
        "schema": "earnings_sparse_history_fallback_level_build_receipt_v1",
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
        "target_period_actuals_included": False,
        "heldout_opened": False,
        "claim_boundary": "development-panel adaptive search; no unseen-company claim",
    }
    write_new(output / "receipt.json", receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template-input", type=Path, required=True)
    parser.add_argument("--parent-candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.template_input.resolve(),
                           args.parent_candidate.resolve(),
                           args.output.resolve()), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

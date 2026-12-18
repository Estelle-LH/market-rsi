#!/usr/bin/env python3
"""Freeze a 16-child point-in-time forecasting level from the 3.56 parent.

Unlike the preceding identity level, every child is executable before the
target quarter is reported.  Children may use only public history available at
the cutoff, and must abstain rather than substitute target-period actuals.
"""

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


LEVEL = 12


def _child(index: int, family: str, rule: str, evidence: str,
           update: str, failure: str) -> dict[str, str]:
    return {
        "child_id": f"pit-l{LEVEL}-child-{index:02d}",
        "hypothesis": (
            f"A point-in-time {family} forecast can improve a residual target "
            "without using target-period actuals or changing unrelated targets."
        ),
        "mechanism_family": family,
        "target_selection_rule": rule,
        "evidence_needed": evidence,
        "forecast_update_rule": update,
        "expected_failure_mode": failure,
    }


CHILDREN = (
    _child(0, "lease_revenue_seasonal_growth_forecast",
           "Update only CIK0000003545 T001, holding every other target fixed.",
           "At least two comparable historical Alico land/leasing revenue quarters, including the prior-year fiscal quarter when available, and any quantified scope change known by the cutoff.",
           "Start from the prior-year same fiscal quarter. Apply the median year-over-year growth observed in the two latest comparable quarters; include a disclosed scope change only when it is quantified. Use the latest comparable quarter as fallback and never use target-quarter actuals.",
           "Comparable segment history is absent, scope changes dominate, or the resulting estimate depends on an undisclosed target-quarter value."),
    _child(1, "citrus_expense_seasonal_run_rate_forecast",
           "Update only CIK0000003545 T002, holding every other target fixed.",
           "Historical same-quarter Citrus operating expense plus at least one later comparable expense observation and any quantified acreage or harvested-box change known by the cutoff.",
           "Forecast from the prior-year same quarter, scaled by the median of recent comparable expense growth rates. If a quantified acreage or harvested-box change is available, use it instead of the generic growth factor. Do not require target-quarter components.",
           "Historical expense scope is inconsistent or no pre-target growth or operating-volume signal is available."),
    _child(2, "operating_cash_flow_seasonal_robust_forecast",
           "Update only CIK0000003545 T004, holding every other target fixed.",
           "At least two historical comparable fiscal-quarter operating-cash-flow observations available before the target quarter.",
           "Use the median of the two most recent comparable same-fiscal-quarter cash-flow observations; if only one same-quarter observation exists, shrink it halfway toward the median of the latest four reported quarters. Preserve sign and units.",
           "Quarterly cash flow cannot be derived consistently from disclosed cumulative statements or history is too sparse."),
    _child(3, "unfunded_commitment_damped_rollforward_forecast",
           "Update only CIK0000017313 T005, holding every other target fixed.",
           "At least three dated unfunded-commitment balances before the target date, or two balances plus quantified new commitments and fundings.",
           "Extrapolate one quarter from the latest balance using one-half of the median sequential change across the two latest intervals. Clamp at zero and within the historical min/max expanded by 10 percent. Never require the target-date balance.",
           "Balance definitions change, dated history is insufficient, or one-off portfolio activity makes the rollforward non-comparable."),
    _child(4, "gross_margin_yoy_change_carry_forecast",
           "Update only CIK0000021076 T001, holding every other target fixed.",
           "Clorox gross margin for the latest reported quarter, its prior-year comparable, and the prior-year target fiscal quarter.",
           "Apply the latest observed year-over-year gross-margin change to the prior-year target-quarter margin, shrinking the change by 50 percent. Clip to the range of the latest four comparable quarterly margins.",
           "Margin basis changes, comparable quarters are missing, or the latest movement is driven by a disclosed one-time item that cannot be normalized."),
    _child(5, "furniture_margin_damped_trend_forecast",
           "Update only CIK0000037472 T002, holding every other target fixed.",
           "Flexsteel gross margins for at least the latest three reported comparable quarters.",
           "Forecast the target margin as the latest margin plus one-half of the median of the two latest sequential changes. Clip to the min/max of the latest four quarters plus or minus 100 basis points.",
           "Quarterly margins use incompatible definitions or fewer than three comparable observations exist."),
    _child(6, "equipment_margin_recent_median_forecast",
           "Update only CIK0000069633 T002, holding every other target fixed.",
           "NAPCO equipment-only gross margin for at least two reported quarters before the target quarter.",
           "Use the median of the two latest equipment-only gross margins. If three or more comparable quarters exist, use the recency-weighted median and clip to their observed range.",
           "Only consolidated margins are available or equipment revenue and cost cannot be put on a consistent basis."),
    _child(7, "first_quarter_cash_conversion_forecast",
           "Update only CIK0000080420 T002, holding every other target fixed.",
           "Powell prior-year first-quarter operating cash flow plus latest disclosed revenue growth and at least one additional historical first-quarter cash-flow observation.",
           "Start from prior-year first-quarter operating cash flow and scale by the smaller-magnitude of latest year-over-year revenue growth and the median first-quarter cash-flow growth. Winsorize the growth factor to minus 50 through plus 50 percent.",
           "Cash-flow quarter cannot be isolated, the prior-year quarter is missing, or revenue and cash-flow scope differ materially."),
    _child(8, "nine_month_origination_seasonal_completion_forecast",
           "Update only CIK0000278166 T001, holding every other target fixed.",
           "Cavco current first-six-month consumer-loan originations and a historical third-quarter share or third-quarter amount under the same product definition.",
           "Add current six-month originations to a third-quarter forecast equal to the median historical third-quarter share of first-half originations. With only one historical share, shrink it 50 percent toward one-half of current first-half originations.",
           "Loan-product scope changes or neither a historical third quarter nor a stable first-half relationship is available."),
    _child(9, "six_month_capex_seasonal_completion_forecast",
           "Update only CIK0000310354 T003, holding every other target fixed.",
           "Standex current first-quarter capex and at least one historical second-quarter capex or six-month/first-quarter pair.",
           "Add current first-quarter capex to a second-quarter forecast based on the median historical Q2-to-Q1 ratio, clipped between 0.5 and 2.0. Preserve the target sign convention.",
           "Cash capex cannot be separated from noncash additions or historical constituent quarters are unavailable."),
    _child(10, "regional_revenue_yoy_forecast",
           "Update only CIK0000849146 T002, holding every other target fixed.",
           "LifeVantage Asia/Pacific and Europe revenue for the prior-year target quarter plus at least two recent comparable regional observations.",
           "Apply the median recent regional year-over-year growth rate to the prior-year target-quarter regional revenue. Clip growth to the observed range of the latest four comparable regional quarters.",
           "Region definitions change or comparable regional revenue is not disclosed for enough periods."),
    _child(11, "pawn_merchandise_margin_recent_median_forecast",
           "Update only CIK0000876523 T003, holding every other target fixed.",
           "EZCORP U.S. Pawn merchandise gross margin for at least two reported quarters before the target quarter.",
           "Use the median of the two latest U.S. Pawn merchandise margins; when a prior-year target-quarter margin exists, average it with that median. Never substitute consolidated retail margin.",
           "Merchandise margin is not separable from pawn fees or the disclosed scope changes across quarters."),
    _child(12, "obligation_schedule_damped_change_forecast",
           "Update only CIK0000880807 T004, holding every other target fixed.",
           "At least two pre-target dated disclosures of the amount of performance obligations expected within twelve months.",
           "Forecast one interval ahead using one-half of the latest sequential change, then clip to the min/max of the observed dated balances expanded by 10 percent.",
           "Timing buckets or definitions differ across dates, or fewer than two exact amounts are available."),
    _child(13, "selling_marketing_revenue_ratio_forecast",
           "Update only CIK0000946581 T004, holding every other target fixed.",
           "Take-Two selling and marketing expense and net revenue for at least two reported comparable quarters plus a pre-target revenue outlook or seasonal revenue anchor.",
           "Estimate the target-quarter selling-and-marketing-to-revenue ratio as the median of the two latest quarters, then multiply by the prior-year target-quarter revenue scaled by the latest observed year-over-year revenue growth. Use only pre-target disclosures.",
           "Expense classification changes, quarterly revenue anchor is missing, or the ratio is distorted by an unquantified launch campaign."),
    _child(14, "operating_cash_flow_revenue_conversion_forecast",
           "Update only CIK0000003545 T004, holding every other target fixed.",
           "At least three historical Alico quarters with both revenue and operating cash flow, including a seasonal comparable quarter.",
           "Use the median operating-cash-flow-to-revenue ratio from comparable quarters and multiply by a revenue forecast formed from prior-year same-quarter revenue and recent year-over-year growth. Clip the ratio to the historical interquartile range.",
           "Cash-flow conversion is unstable, quarterly cash flow cannot be isolated, or revenue scope is inconsistent."),
    _child(15, "paired_margin_robust_forecast",
           "For CIK0000021076 update only T001, and for CIK0000037472 update only T002, holding every other target fixed.",
           "For each issuer independently, at least three comparable historical gross margins before the target quarter.",
           "For each issuer independently, forecast the median of the latest three margins plus one-half of the latest sequential change, clipped to the observed three-quarter range. Abstain only for the issuer lacking sufficient history.",
           "An issuer lacks three comparable quarters or margin definitions changed materially."),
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
    packet["starting_point"] = "exact frozen 3.56 parent; target-period actuals excluded"
    packet["score_visible"] = False
    packet["residual_focus"] = {
        "selection": "development residual identities; mechanisms use pre-target public history only",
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
        "proposal_author": "root_agent_residual_forecast",
        "advisor_prediction_values_visible": False,
        "target_period_actuals_visible": False,
        "reward_visible_during_execution": False,
    }
    output.mkdir(parents=True, mode=0o700)
    input_binding = write_new(output / "input.json", packet)
    children_binding = write_new(output / "children.json", children)
    receipt = {
        "schema": "earnings_residual_forecast_level_build_receipt_v1",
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
    receipt = build(args.template_input.resolve(), args.parent_candidate.resolve(),
                    args.output.resolve())
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

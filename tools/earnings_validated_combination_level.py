#!/usr/bin/env python3
"""Freeze 16 mechanism-combination children from the exact 3.60 parent."""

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


LEVEL = 14

CAVCO_EVIDENCE = "Cavco current first-six-month consumer-loan originations under the target product definition."
CAVCO_UPDATE = "For Cavco T001, forecast nine-month originations as 1.5 times the current six-month total."


def _child(index: int, family: str, targets: str, evidence: str,
           update: str, failure: str) -> dict[str, str]:
    return {
        "child_id": f"pit-l{LEVEL}-child-{index:02d}",
        "hypothesis": f"Combining the independently positive Cavco completion rule with {family} can improve the 3.60 parent without reward access during execution.",
        "mechanism_family": family,
        "target_selection_rule": targets,
        "evidence_needed": evidence,
        "forecast_update_rule": update,
        "expected_failure_mode": failure,
    }


def _combo(index: int, family: str, extra_target: str,
           extra_evidence: str, extra_update: str, failure: str) -> dict[str, str]:
    return _child(
        index,
        family,
        f"For CIK0000278166 update only T001; {extra_target} holding every other target fixed.",
        f"{CAVCO_EVIDENCE} Independently, {extra_evidence}",
        f"{CAVCO_UPDATE} Independently, {extra_update} Abstain only for the issuer whose evidence is insufficient.",
        failure,
    )


CHILDREN = (
    _child(0, "validated_loan_origination_completion",
           "Update only CIK0000278166 T001, holding every other target fixed.",
           CAVCO_EVIDENCE,
           CAVCO_UPDATE,
           "The six-month amount is unavailable or product scope is inconsistent."),
    _combo(1, "loan_completion_plus_commitment_carry",
           "for CIK0000017313 update only T005,",
           "the latest exact unfunded-commitment balance is available.",
           "carry the latest exact unfunded-commitment balance forward unchanged.",
           "Either amount is unavailable on a comparable basis."),
    _combo(2, "loan_completion_plus_capex_run_rate",
           "for CIK0000310354 update only T003,",
           "Standex current first-quarter cash capex is available.",
           "forecast six-month cash capex as twice first-quarter cash capex, preserving sign.",
           "Current half-year inputs are unavailable or noncash additions contaminate capex."),
    _combo(3, "loan_completion_plus_clorox_sparse_mean",
           "for CIK0000021076 update only T001,",
           "at least two pre-target comparable Clorox quarterly gross margins are available.",
           "use the arithmetic mean of the two latest available comparable Clorox quarterly margins.",
           "Comparable margin or origination history is insufficient."),
    _combo(4, "loan_completion_plus_flexsteel_latest_carry",
           "for CIK0000037472 update only T002,",
           "the latest pre-target comparable Flexsteel quarterly gross margin is available.",
           "carry the latest comparable Flexsteel quarterly gross margin forward unchanged.",
           "The latest margin or current originations are unavailable."),
    _combo(5, "loan_completion_plus_napco_two_margin_mean",
           "for CIK0000069633 update only T002,",
           "the two latest pre-target NAPCO equipment-only gross margins are available.",
           "use the arithmetic mean of the two latest equipment-only margins.",
           "Equipment-only margin history is insufficient or product scope changes."),
    _combo(6, "loan_completion_plus_obligation_carry",
           "for CIK0000880807 update only T004,",
           "the latest exact next-twelve-month performance-obligation amount is available.",
           "carry the latest exact next-twelve-month obligation amount forward unchanged.",
           "The timing bucket or current origination total is unavailable."),
    _combo(7, "loan_completion_plus_marketing_latest_carry",
           "for CIK0000946581 update only T004,",
           "the latest pre-target quarterly selling and marketing expense is available on a comparable basis.",
           "carry the latest comparable quarterly selling and marketing expense forward unchanged.",
           "Expense classification changes or current originations are unavailable."),
    _combo(8, "loan_completion_plus_pawn_margin_carry",
           "for CIK0000876523 update only T003,",
           "the latest pre-target U.S. Pawn merchandise margin is available.",
           "carry the latest U.S. Pawn merchandise margin forward unchanged.",
           "The pawn-specific margin or current originations are unavailable."),
    _combo(9, "loan_completion_plus_powell_annual_ocf_rate",
           "for CIK0000080420 update only T002,",
           "Powell latest full-year operating cash flow and a target-compatible four-quarter period are available.",
           "forecast first-quarter operating cash flow as one quarter of the latest full-year operating cash flow.",
           "The annual cash-flow scope is incompatible or current originations are unavailable."),
    _combo(10, "loan_completion_plus_lease_latest_carry",
           "for CIK0000003545 update only T001,",
           "the latest pre-target comparable quarterly Alico land/leasing revenue is available.",
           "carry the latest comparable quarterly land/leasing revenue forward unchanged.",
           "Segment scope cannot be matched or current originations are unavailable."),
    _combo(11, "loan_completion_plus_citrus_expense_latest_carry",
           "for CIK0000003545 update only T002,",
           "the latest pre-target comparable quarterly Alico Citrus operating expense is available.",
           "carry the latest comparable quarterly Citrus operating expense forward unchanged.",
           "Expense scope cannot be matched or current originations are unavailable."),
    _combo(12, "loan_completion_plus_alico_ocf_seasonal_carry",
           "for CIK0000003545 update only T004,",
           "a prior-year comparable first-fiscal-quarter Alico operating cash flow is available.",
           "carry the prior-year comparable first-fiscal-quarter operating cash flow forward unchanged.",
           "The comparable fiscal quarter cannot be isolated or current originations are unavailable."),
    _child(13, "loan_completion_plus_commitment_and_capex",
           "For CIK0000278166 update only T001; for CIK0000017313 update only T005; for CIK0000310354 update only T003, holding every other target fixed.",
           f"{CAVCO_EVIDENCE} Independently, the latest exact unfunded-commitment balance and Standex current first-quarter cash capex are available.",
           f"{CAVCO_UPDATE} Independently carry the commitment balance forward and forecast six-month capex as twice first-quarter cash capex; abstain per issuer when needed.",
           "One or more issuer-specific inputs are unavailable."),
    _child(14, "loan_completion_plus_clorox_and_capex",
           "For CIK0000278166 update only T001; for CIK0000021076 update only T001; for CIK0000310354 update only T003, holding every other target fixed.",
           f"{CAVCO_EVIDENCE} Independently, two Clorox quarterly margins and Standex first-quarter cash capex are available.",
           f"{CAVCO_UPDATE} Independently use the mean of two Clorox margins and twice first-quarter Standex capex; abstain per issuer when needed.",
           "One or more issuer-specific inputs are unavailable."),
    _child(15, "loan_completion_plus_three_neutral_fallbacks",
           "For CIK0000278166 update only T001; for CIK0000017313 update only T005; for CIK0000021076 update only T001; for CIK0000310354 update only T003, holding every other target fixed.",
           f"{CAVCO_EVIDENCE} Independently, the latest commitment balance, two Clorox quarterly margins, and Standex first-quarter capex are available.",
           f"{CAVCO_UPDATE} Independently carry the commitment balance, average two Clorox margins, and double first-quarter capex; abstain per issuer when needed.",
           "One or more issuer-specific inputs are unavailable."),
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
    packet["starting_point"] = "exact frozen 3.60 parent; combine independently evaluated public mechanisms"
    packet["score_visible"] = False
    packet["combination_policy"] = {
        "validated_component": "Cavco six-to-nine-month completion rule from prior frozen level",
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
        "proposal_author": "root_agent_validated_combination",
        "advisor_prediction_values_visible": False,
        "target_period_actuals_visible": False,
        "reward_visible_during_execution": False,
    }
    output.mkdir(parents=True, mode=0o700)
    input_binding = write_new(output / "input.json", packet)
    children_binding = write_new(output / "children.json", children)
    receipt = {
        "schema": "earnings_validated_combination_level_build_receipt_v1",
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
        "claim_boundary": "development-panel adaptive mechanism combination; no unseen-company claim",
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

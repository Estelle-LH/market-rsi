from decimal import Decimal
from pathlib import Path

import pytest

import earnings_point_in_time_level1_execute as module


def test_company_research_uses_original_eight_turn_ceiling():
    assert module.MAX_COMPANY_TURNS == 8
    assert module.FINAL_REASONING_EFFORT == "low"


def companies():
    return [
        {"cik": "CIK0000000001", "company_name": "ALPHA INDUSTRIES INC", "parent_predictions": [
            {"target_id": "T001", "predicted_value": "10"},
            {"target_id": "T002", "predicted_value": "20"}]},
        {"cik": "CIK0000000002", "company_name": "BETA HOLDING CO", "parent_predictions": [
            {"target_id": "T001", "predicted_value": "30"}]},
    ]


def children():
    return [
        {"child_id": "c0", "mechanism_family": "calendar / x",
         "target_selection_rule": "CIK0000000001/T001"},
        {"child_id": "c1", "mechanism_family": "bridge: y",
         "target_selection_rule": "CIK0000000001 T002 and CIK0000000002 T001"},
    ]


def test_child_company_map_requires_explicit_issuers():
    mapped = module.child_company_map(children(), companies())
    assert [row["child_id"] for row in mapped["CIK0000000001"]] == ["c0", "c1"]
    assert [row["child_id"] for row in mapped["CIK0000000002"]] == ["c1"]
    broken = [{"child_id": f"c{i}", "mechanism_family": str(i),
               "target_selection_rule": "unknown"} for i in range(16)]
    with pytest.raises(ValueError, match="explicit known issuer"):
        module.child_company_map(broken, companies())


def test_child_company_map_supports_unique_frozen_company_names():
    named = [{"child_id": "c0", "mechanism_family": "constraint",
              "target_selection_rule": "Only Alpha/T001 and Beta/T001 are eligible."}]
    mapped = module.child_company_map(named, companies())
    assert sorted(mapped) == ["CIK0000000001", "CIK0000000002"]
    aliases = module.company_aliases(companies())
    assert module.allowed_targets(named[0], "CIK0000000001", aliases["CIK0000000001"]) == {"T001"}
    assert module.allowed_targets(named[0], "CIK0000000002", aliases["CIK0000000002"]) == {"T001"}


def test_company_aliases_accept_distinctive_single_token_brand_but_not_generic_prefix():
    panel = [
        {"cik": "CIK0000000001", "company_name": "NAPCO SECURITY TECHNOLOGIES INC",
         "parent_predictions": [{"target_id": "T002", "predicted_value": "10"}]},
        {"cik": "CIK0000000002", "company_name": "CAPITAL SOUTHWEST CORP",
         "parent_predictions": [{"target_id": "T003", "predicted_value": "20"}]},
    ]
    aliases = module.company_aliases(panel)
    assert "napco" in aliases["CIK0000000001"]
    assert "capital" not in aliases["CIK0000000002"]
    child = [{"child_id": "c0", "mechanism_family": "margin",
              "target_selection_rule": "Evaluate only NAPCO T002."}]
    assert list(module.child_company_map(child, panel)) == ["CIK0000000001"]


def test_parse_execution_rejects_updates_on_abstention():
    response = {"status": "completed", "output": [{"type": "message", "content": [
        {"type": "output_text", "text": '{"schema":"earnings_point_in_time_company_execution_v1","results":[{"child_id":"c0","applied":false,"updates":[{"target_id":"T001","predicted_value":"11"}],"evidence_files":[],"explanation":"no"}]}' }
    ]}]}
    with pytest.raises(ValueError, match="Applied status"):
        module.parse_execution(response, ["c0"], ["T001"])


def test_validate_execution_accepts_reusable_completed_value():
    value = {"schema": "earnings_point_in_time_company_execution_v1", "results": [
        {"child_id": "c0", "applied": True,
         "updates": [{"target_id": "T001", "predicted_value": "11"}],
         "evidence_files": ["filing.txt"], "explanation": "complete"}]}
    assert module.validate_execution(value, ["c0"], ["T001"], {"c0": {"T001"}}) == value
    with pytest.raises(ValueError, match="undeclared target"):
        module.validate_execution(value, ["c0"], ["T001"], {"c0": {"T002"}})


def test_validate_execution_drops_unchanged_context_but_rejects_changed_undeclared_target():
    value = {"schema": "earnings_point_in_time_company_execution_v1", "results": [
        {"child_id": "c0", "applied": True, "updates": [
            {"target_id": "T001", "predicted_value": "10"},
            {"target_id": "T002", "predicted_value": "21"}],
         "evidence_files": ["filing.txt"], "explanation": "complete"}]}
    normalized = module.validate_execution(value, ["c0"], ["T001", "T002"],
                                           {"c0": {"T002"}}, {"T001": "10", "T002": "20"})
    assert normalized["results"][0]["updates"] == [
        {"target_id": "T002", "predicted_value": "21"}]
    value["results"][0]["updates"] = [{"target_id": "T001", "predicted_value": "11"}]
    with pytest.raises(ValueError, match="undeclared target"):
        module.validate_execution(value, ["c0"], ["T001", "T002"],
                                  {"c0": {"T002"}}, {"T001": "10", "T002": "20"})


def test_validate_execution_normalizes_applied_all_noop_to_abstention():
    value = {"schema": "earnings_point_in_time_company_execution_v1", "results": [
        {"child_id": "c0", "applied": True,
         "updates": [{"target_id": "T001", "predicted_value": "10"}],
         "evidence_files": ["filing.txt"], "explanation": "same effective prediction"}]}
    normalized = module.validate_execution(value, ["c0"], ["T001"], {"c0": {"T001"}},
                                           {"T001": "10"})
    assert normalized["results"][0]["applied"] is False
    assert normalized["results"][0]["updates"] == []


def test_response_turn_orders_numeric_global_turns():
    paths = [Path("99-response.json"), Path("104-response.json"), Path("7-response.json")]
    assert [path.name for path in sorted(paths, key=module.response_turn, reverse=True)] == [
        "104-response.json", "99-response.json", "7-response.json"]


def test_allowed_targets_are_scoped_to_each_company():
    child = {"child_id": "c", "target_selection_rule":
             "CIK0000000001/T001 and T002; CIK0000000002 T003"}
    assert module.allowed_targets(child, "CIK0000000001") == {"T001", "T002"}
    assert module.allowed_targets(child, "CIK0000000002") == {"T003"}


def test_direct_selected_target_excludes_later_input_target():
    child = {"child_id": "c", "target_selection_rule":
             "Select only CIK0000000001/T005, using parent T002 as a fixed input."}
    assert module.allowed_targets(child, "CIK0000000001") == {"T005"}


def test_named_update_only_clause_keeps_multiple_outputs_but_not_fixed_input():
    child = {"child_id": "c", "target_selection_rule":
             "This selects Alpha: update only T001 and T002, explicitly holding T003 fixed."}
    aliases = module.company_aliases(companies())
    assert module.allowed_targets(child, "CIK0000000001", aliases["CIK0000000001"]) == {"T001", "T002"}


def test_named_select_only_clause_excludes_later_fixed_input():
    child = {"child_id": "c", "target_selection_rule":
             "Select only Alpha T002. Treat parent T001 as a fixed input; do not update it."}
    aliases = module.company_aliases(companies())
    assert module.allowed_targets(child, "CIK0000000001", aliases["CIK0000000001"]) == {"T002"}


def test_explicit_universal_sales_scope_uses_structured_question_headers():
    child = {"child_id": "c", "target_selection_rule":
             "For each issuer, consider targets requesting a three-month sales or revenue level."}
    questions = """### T001 | Segment sales for the three months ended X | kind=amount | unit=USD
Question
### T002 | year-over-year increase in sales for the three months ended X | kind=amount | unit=USD
Question
### T003 | expense as a percentage of revenue, three months ended X | kind=percentage | unit=percent
Question
### T004 | Product revenue for the six months ended X | kind=amount | unit=USD
Question
### T005 | Channel revenue for the three months ended X | kind=amount | unit=USD
Question
"""
    assert module.universal_sales_revenue_targets(child, questions) == {"T001", "T005"}
    broad = {"child_id": "c2", "target_selection_rule":
             "For each issuer consider revenue amounts over three, six or nine months."}
    assert module.universal_sales_revenue_targets(broad, questions) == {"T001", "T004", "T005"}
    within = {"child_id": "c3", "target_selection_rule":
              "Within each issuer consider standalone three-month net-sales targets."}
    assert module.universal_sales_revenue_targets(within, questions) == {"T001", "T005"}


def test_explicit_universal_margin_scope_uses_percentage_headers():
    child = {"child_id": "c", "target_selection_rule":
             "Select only percentage targets explicitly measuring gross profit margin for a single three-month period."}
    questions = """### T001 | Gross margin for the three months ended X | kind=percentage | unit=percent
### T002 | Gross margin as a percent of net sales for the quarter ended X | kind=percentage | unit=percent
### T003 | Gross profit as a percentage of revenue for the nine months ended X | kind=percentage | unit=percent
### T004 | Interest rate for the three months ended X | kind=percentage | unit=percent
### T005 | Gross profit percentage, three months ended X | kind=percentage | unit=percent
"""
    assert module.universal_margin_targets(child, questions) == {"T001", "T002", "T005"}


def test_explicit_universal_operating_cash_flow_scope_excludes_components():
    child = {"child_id": "c", "target_selection_rule":
             "Consider all and only packet targets explicitly requesting total net cash provided by or used in operating activities, including equivalent operating-cash-flow wording."}
    questions = """### T001 | Net cash provided by operating activities for the three months ended X | kind=amount | unit=USD
### T002 | Change in inventory included in operating cash flow | kind=amount | unit=USD
### T003 | Net cash used in operating activities for the quarter ended X | kind=amount | unit=USD
### T004 | Operating cash flow margin | kind=percentage | unit=percent
### T005 | Contract asset change in operating activities | kind=amount | unit=USD
"""
    assert module.universal_operating_cash_flow_targets(child, questions) == {"T001", "T003"}


def test_merge_keeps_siblings_independent():
    execution = {"CIK0000000001": {"results": [
        {"child_id": "c0", "updates": [{"target_id": "T001", "predicted_value": "11"}]},
        {"child_id": "c1", "updates": [{"target_id": "T002", "predicted_value": "22"}]},
    ]}, "CIK0000000002": {"results": [
        {"child_id": "c1", "updates": [{"target_id": "T001", "predicted_value": "33"}]},
    ]}}
    merged = module.merge_candidates(companies(), execution, children())
    assert [row["predicted_value"] for row in merged["c0"]["CIK0000000001"]["predictions"]] == ["11", "20"]
    assert [row["predicted_value"] for row in merged["c1"]["CIK0000000001"]["predictions"]] == ["10", "22"]
    assert merged["c1"]["CIK0000000002"]["predictions"][0]["predicted_value"] == "33"


def test_select_requires_positive_gain_and_family_diversity():
    rows = [
        {"child_id": "c0", "mechanism_family": "calendar / a", "score": {"mean": "3.2", "delta_vs_parent": "0.2"}},
        {"child_id": "c1", "mechanism_family": "calendar / b", "score": {"mean": "3.3", "delta_vs_parent": "0.3"}},
        {"child_id": "c2", "mechanism_family": "bridge: c", "score": {"mean": "3.1", "delta_vs_parent": "0.1"}},
        {"child_id": "c3", "mechanism_family": "guidance", "score": {"mean": "3.0", "delta_vs_parent": "0"}},
    ]
    assert [row["child_id"] for row in module.select(rows)] == ["c1", "c2"]

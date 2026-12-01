"""Frozen Discovery and sealed-confirmation evaluation contracts.

The 25-company / 125-target training panel is reused Discovery evidence.  A
separate committed panel remains sealed until one candidate is frozen for
confirmation.  This module validates metadata and aggregate results only; it
does not read private questions, labels or held-out contents.
"""

from __future__ import annotations

from decimal import Decimal

import earnings_frontier16 as frontier


PLAN_SCHEMA = "earnings_evaluation_plan_v1"
DISCOVERY_SCHEMA = "earnings_discovery_result_v1"
CONFIRMATION_REQUEST_SCHEMA = "earnings_confirmation_request_v1"
CONFIRMATION_RESULT_SCHEMA = "earnings_confirmation_result_v1"
TARGET_STATUSES = {"SCORED", "EXECUTION_FAILURE", "NOT_MEASURED"}
DEVELOPMENT_DECISIONS = {
    "test_promising_idea", "adopt_capability", "advance_prediction_branch",
    "retain_followup", "stop_recipe", "not_yet_decided",
}


def _score(value, label):
    if type(value) not in (int, float) or type(value) is bool or not 0 <= value <= 5:
        raise ValueError(f"{label} must be a numeric score in [0,5]")


def _award(value):
    if type(value) not in (int, float) or type(value) is bool or not 0 <= value <= 1:
        raise ValueError("Target award must be numeric in [0,1]")


def _candidate(value, label):
    if not isinstance(value, dict) or set(value) != {"node_id", "artifact"}:
        raise ValueError(f"Exact {label} candidate required")
    frontier._identifier(value["node_id"], f"{label} candidate ID")
    frontier._binding(value["artifact"], f"{label} candidate")


def validate_plan(plan):
    fields = {"schema", "experiment_id", "source_commit", "candidate", "actual_parent",
              "prediction_reference", "discovery_panel", "confirmation_panel_commitment",
              "metric", "exposure_policy"}
    if not isinstance(plan, dict) or set(plan) != fields or plan["schema"] != PLAN_SCHEMA:
        raise ValueError("Exact evaluation plan required")
    frontier._identifier(plan["experiment_id"], "experiment ID")
    if not isinstance(plan["source_commit"], str) or frontier.COMMIT.fullmatch(plan["source_commit"]) is None:
        raise ValueError("Exact Source commit required")
    _candidate(plan["candidate"], "frozen")
    _candidate(plan["actual_parent"], "actual-parent")
    reference = plan["prediction_reference"]
    if not isinstance(reference, dict) or set(reference) != {"node_id", "score", "evidence"}:
        raise ValueError("Exact prediction reference required")
    frontier._identifier(reference["node_id"], "prediction reference ID")
    _score(reference["score"], "Prediction reference")
    frontier._evidence(reference["evidence"], "prediction reference")
    panel = plan["discovery_panel"]
    if not isinstance(panel, dict) or set(panel) != {"manifest", "companies"}:
        raise ValueError("Exact Discovery panel required")
    frontier._binding(panel["manifest"], "Discovery panel manifest")
    companies = panel["companies"]
    if not isinstance(companies, list) or len(companies) != 25:
        raise ValueError("Discovery requires exactly 25 companies")
    company_ids = set()
    target_ids = set()
    for company in companies:
        if not isinstance(company, dict) or set(company) != {"company_id", "target_ids"}:
            raise ValueError("Exact Discovery company fields required")
        frontier._identifier(company["company_id"], "company ID")
        targets = company["target_ids"]
        if not isinstance(targets, list) or len(targets) != 5 or len(set(targets)) != 5:
            raise ValueError("Every company requires exactly five distinct targets")
        for target_id in targets:
            frontier._identifier(target_id, "target ID")
        if company["company_id"] in company_ids or target_ids.intersection(targets):
            raise ValueError("Company and target identities must be globally distinct")
        company_ids.add(company["company_id"])
        target_ids.update(targets)
    if len(target_ids) != 125:
        raise ValueError("Discovery requires exactly 125 distinct targets")
    frontier._binding(plan["confirmation_panel_commitment"], "sealed confirmation panel")
    if plan["metric"] != {"schema": "company_equal_fractional_award_v1",
                          "targets_per_company": 5, "score_min": 0, "score_max": 5}:
        raise ValueError("Frozen company-equal metric required")
    if plan["exposure_policy"] != {
        "discovery": "reused_training",
        "confirmation": "sealed_until_single_candidate_frozen",
        "confirmation_contents_available_to_researcher": False,
    }:
        raise ValueError("Frozen Discovery/confirmation exposure policy required")
    return plan


def _result_map(plan, result):
    planned = {company["company_id"]: company for company in plan["discovery_panel"]["companies"]}
    rows = result["company_results"]
    if not isinstance(rows, list) or len({row.get("company_id") for row in rows}) != len(rows):
        raise ValueError("Distinct company results required")
    if any(not isinstance(row, dict) or set(row) != {"company_id", "target_results", "company_score", "evidence"}
           for row in rows):
        raise ValueError("Exact company result fields required")
    if not {row["company_id"] for row in rows} <= set(planned):
        raise ValueError("Discovery result contains an undeclared company")
    return planned, rows


def validate_discovery(plan, result):
    validate_plan(plan)
    fields = {"schema", "experiment_id", "plan_sha256", "candidate", "evaluation_scope",
              "status", "company_results", "coverage", "company_equal_score",
              "prediction_decision", "development_decision", "cost_nano_usd", "closure"}
    if (not isinstance(result, dict) or set(result) != fields or result["schema"] != DISCOVERY_SCHEMA
            or result["experiment_id"] != plan["experiment_id"]
            or result["plan_sha256"] != frontier.digest(plan)
            or result["candidate"] != plan["candidate"]
            or result["evaluation_scope"] != "discovery"):
        raise ValueError("Discovery result must bind the exact frozen plan and candidate")
    if result["status"] not in {"COMPLETE", "PARTIAL"}:
        raise ValueError("Discovery status must be COMPLETE or PARTIAL")
    if result["development_decision"] not in DEVELOPMENT_DECISIONS:
        raise ValueError("Known development decision required")
    if type(result["cost_nano_usd"]) is not int or result["cost_nano_usd"] < 0:
        raise ValueError("Settled nonnegative Discovery cost required")
    frontier._binding(result["closure"], "Discovery closure")
    planned, rows = _result_map(plan, result)
    scored_targets = 0
    complete_company_scores = []
    for row in rows:
        targets = row["target_results"]
        expected = set(planned[row["company_id"]]["target_ids"])
        if (not isinstance(targets, list) or len({target.get("target_id") for target in targets}) != len(targets)
                or {target.get("target_id") for target in targets} != expected):
            raise ValueError("Each reported company must cover its exact five targets")
        awards = []
        for target in targets:
            if not isinstance(target, dict) or set(target) != {"target_id", "status", "award", "evidence"}:
                raise ValueError("Exact target result fields required")
            if target["status"] not in TARGET_STATUSES:
                raise ValueError("Known target status required")
            frontier._evidence(target["evidence"], "target result")
            if target["status"] == "SCORED":
                _award(target["award"])
                awards.append(Decimal(str(target["award"])))
                scored_targets += 1
            elif target["award"] is not None:
                raise ValueError("Unscored target cannot receive an invented award")
        frontier._evidence(row["evidence"], "company result")
        if len(awards) == 5:
            expected_score = float(sum(awards))
            _score(row["company_score"], "Company")
            if Decimal(str(row["company_score"])) != Decimal(str(expected_score)):
                raise ValueError("Company score must equal the five target awards")
            complete_company_scores.append(Decimal(str(row["company_score"])))
        elif row["company_score"] is not None:
            raise ValueError("Incomplete company cannot receive an invented score")
    coverage = result["coverage"]
    expected_coverage = {"companies_reported": len(rows),
                         "companies_complete": len(complete_company_scores),
                         "targets_scored": scored_targets,
                         "companies_expected": 25, "targets_expected": 125}
    if coverage != expected_coverage:
        raise ValueError("Discovery coverage declaration differs from actual results")
    complete = len(rows) == 25 and len(complete_company_scores) == 25 and scored_targets == 125
    if result["status"] == "COMPLETE" and not complete:
        raise ValueError("COMPLETE Discovery requires 25 companies and 125 scored targets")
    if result["status"] == "PARTIAL" and complete:
        raise ValueError("Fully covered Discovery cannot be labelled PARTIAL")
    if complete:
        expected_score = sum(complete_company_scores) / Decimal(25)
        _score(result["company_equal_score"], "Company-equal")
        if Decimal(str(result["company_equal_score"])) != expected_score:
            raise ValueError("Company-equal score must average all 25 company scores")
        expected_decision = ("discovery_advance" if expected_score > Decimal(str(plan["prediction_reference"]["score"]))
                             else "retain_parent")
        if result["prediction_decision"] != expected_decision:
            raise ValueError("Discovery prediction decision differs from frozen comparator rule")
    elif result["company_equal_score"] is not None or result["prediction_decision"] != "inconclusive":
        raise ValueError("Partial Discovery cannot claim a full score or prediction advance")
    return result


def validate_confirmation_request(plan, discovery, request):
    validate_discovery(plan, discovery)
    if discovery["status"] != "COMPLETE":
        raise ValueError("Confirmation requires complete Discovery coverage")
    fields = {"schema", "experiment_id", "plan_sha256", "discovery_result",
              "frozen_candidate", "confirmation_panel_commitment", "mutation_locked"}
    if (not isinstance(request, dict) or set(request) != fields
            or request["schema"] != CONFIRMATION_REQUEST_SCHEMA
            or request["experiment_id"] != plan["experiment_id"]
            or request["plan_sha256"] != frontier.digest(plan)
            or request["frozen_candidate"] != plan["candidate"]
            or request["confirmation_panel_commitment"] != plan["confirmation_panel_commitment"]
            or request["mutation_locked"] is not True):
        raise ValueError("Confirmation request must freeze the exact Discovery candidate and sealed panel")
    frontier._binding(request["discovery_result"], "Discovery result")
    return request


def validate_confirmation(plan, discovery, request, result):
    validate_confirmation_request(plan, discovery, request)
    fields = {"schema", "experiment_id", "request_sha256", "candidate", "evaluation_scope",
              "status", "aggregate_score", "prediction_decision", "evidence", "closure",
              "cost_nano_usd"}
    if (not isinstance(result, dict) or set(result) != fields
            or result["schema"] != CONFIRMATION_RESULT_SCHEMA
            or result["experiment_id"] != plan["experiment_id"]
            or result["request_sha256"] != frontier.digest(request)
            or result["candidate"] != plan["candidate"]
            or result["evaluation_scope"] != "confirmation"
            or result["status"] not in {"COMPLETE", "INCOMPLETE"}):
        raise ValueError("Confirmation result must bind the exact frozen request and candidate")
    frontier._evidence(result["evidence"], "confirmation result")
    frontier._binding(result["closure"], "confirmation closure")
    if type(result["cost_nano_usd"]) is not int or result["cost_nano_usd"] < 0:
        raise ValueError("Settled nonnegative confirmation cost required")
    if result["status"] == "COMPLETE":
        _score(result["aggregate_score"], "Confirmation aggregate")
        expected = ("confirmed_advance" if result["aggregate_score"] > plan["prediction_reference"]["score"]
                    else "retain_parent")
        if result["prediction_decision"] != expected:
            raise ValueError("Confirmation decision differs from frozen comparator rule")
    elif result["aggregate_score"] is not None or result["prediction_decision"] != "inconclusive":
        raise ValueError("Incomplete confirmation cannot claim a score or prediction advance")
    return result

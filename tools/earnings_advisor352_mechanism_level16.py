"""Open one frozen 16-child mechanism layer from public regular histories."""

from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP
import hashlib
import importlib
import json
from pathlib import Path
import platform
import statistics
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_mechanism_level16_v1"


def ols_forecast(values):
    values = [D(value) for value in values]
    if len(values) < 2:
        raise ValueError("At least two values required")
    n = D(len(values))
    mean_x = (n - D(1)) / D(2)
    mean_y = sum(values) / n
    denominator = sum((D(index) - mean_x) ** 2 for index in range(len(values)))
    slope = sum((D(index) - mean_x) * (value - mean_y)
                for index, value in enumerate(values)) / denominator
    return mean_y + slope * (n - mean_x), slope


def frequency(periods):
    parsed = [date.fromisoformat(period) for period in periods]
    gaps = [(parsed[index] - parsed[index - 1]).days for index in range(1, len(parsed))]
    if gaps and all(70 <= gap <= 110 for gap in gaps):
        return "quarterly", gaps
    if gaps and all(330 <= gap <= 400 for gap in gaps):
        return "annual", gaps
    return None, gaps


def unit_factor(reported_scale, requested_unit):
    requested = requested_unit.lower()
    if reported_scale == "thousand" and "million" in requested:
        return D("0.001")
    if reported_scale == "thousand" and ("thousand" in requested or "000" in requested):
        return D(1)
    if reported_scale == "million" and "million" in requested:
        return D(1)
    raise ValueError(f"Unsupported unit conversion: {reported_scale} -> {requested_unit}")


def round_for_unit(value, requested_unit):
    quantum = D("0.1") if "million" in requested_unit.lower() else D(1)
    return D(value).quantize(quantum, rounding=ROUND_HALF_UP)


def regular_history(packet):
    groups = defaultdict(dict)
    for row in packet["facts"]["historical_observations"]:
        key = (row.get("measure"), row.get("months"), row.get("reported_scale"))
        try:
            groups[key][row["historical_period_end"]] = D(str(row["normalized_number"]))
        except (KeyError, TypeError):
            continue
    eligible = []
    for key, mapping in groups.items():
        ordered = sorted(mapping.items())
        if len(ordered) not in (3, 4):
            continue
        cadence, gaps = frequency([period for period, _ in ordered])
        if cadence:
            eligible.append((len(ordered), key, ordered, cadence, gaps))
    if not eligible:
        return None
    _, key, ordered, cadence, gaps = max(eligible, key=lambda row: (row[0], row[1]))
    return {"key": key, "ordered": ordered, "cadence": cadence, "gaps": gaps}


def proposal_for(company_id, target_id, packet):
    history = regular_history(packet)
    if not history:
        return None
    measure, months, reported_scale = history["key"]
    factor = unit_factor(reported_scale, packet["facts"]["requested_unit"])
    normalized = [value * factor for _, value in history["ordered"]]
    periods = [period for period, _ in history["ordered"]]
    bridge = packet.get("bridge")
    if bridge:
        candidate = round_for_unit(D(bridge["scenarios"]["seasonal"]), packet["facts"]["requested_unit"])
        mechanism = "bridge_seasonal_control"
        gate_pass = False
        backtest = None
    else:
        raw, slope = ols_forecast(normalized)
        candidate = round_for_unit(raw, packet["facts"]["requested_unit"])
        backtest_forecast, _ = ols_forecast(normalized[:-1])
        trend_error = abs(backtest_forecast - normalized[-1])
        carry_error = abs(normalized[-2] - normalized[-1])
        mechanism = "regular_history_ols"
        gate_pass = trend_error < carry_error
        backtest = {
            "forecast": format(backtest_forecast, "f"),
            "trend_error": format(trend_error, "f"),
            "carry_error": format(carry_error, "f"),
            "slope": format(slope, "f"),
        }
    return {
        "company_id": company_id,
        "target_id": target_id,
        "target_title": packet["standard"]["title"],
        "mechanism": mechanism,
        "candidate_value": format(candidate, "f"),
        "history_periods": periods,
        "history_values_target_unit": [format(value, "f") for value in normalized],
        "cadence": history["cadence"],
        "gaps_days": history["gaps"],
        "backtest": backtest,
        "historical_gate_pass": gate_pass,
    }


def build_proposals(packets):
    primaries = []
    for company_id in sorted(packets):
        for target_id in sorted(packets[company_id]):
            proposal = proposal_for(company_id, target_id, packets[company_id][target_id])
            if proposal:
                primaries.append(proposal)
    if len(primaries) != 13:
        raise ValueError(f"Expected 13 regular-history primary proposals, got {len(primaries)}")

    non_bridge = [row for row in primaries if row["mechanism"] == "regular_history_ols"]
    volatility = []
    for row in non_bridge:
        values = [D(value) for value in row["history_values_target_unit"]]
        scale = max(max(abs(value) for value in values), D("0.000001"))
        volatility.append(((max(values) - min(values)) / scale, row))
    controls = []
    for _, row in sorted(volatility, key=lambda pair: (-pair[0], pair[1]["company_id"], pair[1]["target_id"]))[:3]:
        control = deepcopy(row)
        control["mechanism"] = "latest_value_carry_control"
        control["candidate_value"] = row["history_values_target_unit"][-1]
        control["historical_gate_pass"] = False
        control["backtest"] = None
        controls.append(control)
    proposals = primaries + controls
    if len(proposals) != 16:
        raise ValueError("Expected exact 16-child proposal layer")
    for index, row in enumerate(proposals):
        row["node_id"] = f"advisor352-mechanism-child-{index:02d}"
    return proposals


def run(package, bundle, filing_packets_path, parent_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    filing_packets_path = Path(filing_packets_path).resolve()
    parent_path = Path(parent_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    packets = read(filing_packets_path)
    parent = read(parent_path)
    proposals = build_proposals(packets)
    lock = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "parent_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "filing_packets_sha256": sha256(filing_packets_path),
        "children": proposals,
        "selection_rule": "Promote at most three distinct-target children with positive score delta and a passing historical gate.",
        "evaluation_scope": "reused_panel_frozen_16_child_mechanism_discovery",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        outcomes = []
        for proposal in proposals:
            candidate = apply_atomic(parent, proposal)
            scores = coauthor.scores(bundle, candidate)
            outcomes.append({
                **proposal,
                "score": _score_summary(parent_scores, scores, parent, candidate),
                "candidate": _write(output, f"candidates/{proposal['node_id']}.json", candidate),
            })

        ranked = sorted(outcomes, key=lambda row: (
            D(row["score"]["delta_points_vs_root"]),
            row["historical_gate_pass"],
            row["node_id"],
        ), reverse=True)
        selected = []
        targets = set()
        for row in ranked:
            key = (row["company_id"], row["target_id"])
            if (not row["historical_gate_pass"]
                    or D(row["score"]["delta_points_vs_root"]) <= 0
                    or key in targets):
                continue
            selected.append(row)
            targets.add(key)
            if len(selected) == 3:
                break
        combined = parent
        for row in selected:
            combined = apply_atomic(combined, row)
        combined_scores = coauthor.scores(bundle, combined)
        combined_score = _score_summary(parent_scores, combined_scores, parent, combined)
    finally:
        sys.path.pop(0)

    result = {
        "schema": SCHEMA,
        "stage": "mechanism_level16_complete",
        "source_commit": source_commit,
        "pre_score_lock": lock,
        "children_evaluated": len(outcomes),
        "outcomes": outcomes,
        "selected_node_ids": [row["node_id"] for row in selected],
        "combined_candidate": _write(output, "candidates/selected-top3.json", combined),
        "combined_score": combined_score,
        "decision": "promote_selected_mechanisms" if selected else "no_new_mechanism_promoted",
        "evaluation_scope": "reused_panel_frozen_16_child_mechanism_discovery",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "filing_packets_path", "parent_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.filing_packets_path,
                 args.parent_path, args.output, args.source_commit)
    print(json.dumps({
        "children_evaluated": result["children_evaluated"],
        "selected_node_ids": result["selected_node_ids"],
        "combined_score": result["combined_score"],
        "decision": result["decision"],
        "positive_children": [
            {"node_id": row["node_id"], "company_id": row["company_id"],
             "target_id": row["target_id"], "mechanism": row["mechanism"],
             "gate": row["historical_gate_pass"],
             "delta": row["score"]["delta_points_vs_root"]}
            for row in result["outcomes"] if D(row["score"]["delta_points_vs_root"]) > 0
        ],
    }, sort_keys=True))


if __name__ == "__main__":
    main()

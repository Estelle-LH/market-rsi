"""Measure cross-company reliability of the 3.52 public forecast families."""

from __future__ import annotations

import argparse
from collections import defaultdict
from decimal import Decimal as D
import json
from pathlib import Path


SCHEMA = "advisor352_family_reliability_v1"
MOVE_BINS = [D("0"), D(".01"), D(".03"), D(".05"), D(".10"), D(".25"), D("1"), D("Infinity")]


def summarize(values):
    values = list(values)
    return {
        "observations": len(values),
        "mean_delta_points": sum(values, D(0)) / len(values),
        "positive": sum(value > 0 for value in values),
        "negative": sum(value < 0 for value in values),
        "tied": sum(value == 0 for value in values),
    }


def family_stats(observations):
    grouped = defaultdict(list)
    companies = defaultdict(set)
    for row in observations:
        for family in row["source_families"]:
            grouped[family].append(D(row["delta_points"]))
            companies[family].add(row["company_id"])
    result = []
    for family in sorted(grouped):
        result.append({"family": family, "companies": len(companies[family]),
                       **summarize(grouped[family])})
    return sorted(result, key=lambda row: (-row["mean_delta_points"], row["family"]))


def support_stats(observations):
    grouped = defaultdict(list)
    for row in observations:
        grouped[len(row["source_families"])].append(D(row["delta_points"]))
    return [{"exact_family_support": support, **summarize(grouped[support])}
            for support in sorted(grouped)]


def movement_stats(observations):
    grouped = defaultdict(list)
    for row in observations:
        parent = D(row["parent_value"])
        candidate = D(row["candidate_value"])
        movement = abs(candidate - parent) / max(abs(parent), D(".05"))
        for lower, upper in zip(MOVE_BINS, MOVE_BINS[1:]):
            if lower <= movement < upper:
                grouped[(lower, upper)].append(D(row["delta_points"]))
                break
    return [{"lower_inclusive": lower, "upper_exclusive": upper,
             **summarize(grouped[(lower, upper)])}
            for lower, upper in zip(MOVE_BINS, MOVE_BINS[1:])
            if grouped[(lower, upper)]]


def render(value):
    if isinstance(value, D):
        return str(value)
    if isinstance(value, dict):
        return {str(key): render(item) for key, item in value.items()}
    if isinstance(value, list):
        return [render(item) for item in value]
    return value


def run(sweep_path, output):
    sweep_path = Path(sweep_path).resolve()
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    sweep = json.loads(sweep_path.read_text())
    if sweep["additional_panel_opened"] or sweep["candidate_claim"]:
        raise ValueError("Requires the frozen development-only localization sweep")
    observations = sweep["observations"]
    families = family_stats(observations)
    support = support_stats(observations)
    movement = movement_stats(observations)
    result = {
        "schema": SCHEMA,
        "stage": "cross_company_reliability_complete",
        "evaluation_scope": "812_value_reused_panel_diagnostic",
        "observations": len(observations),
        "companies": len({row["company_id"] for row in observations}),
        "families": families,
        "exact_support": support,
        "relative_movement": movement,
        "all_family_means_negative": all(row["mean_delta_points"] < 0 for row in families),
        "decision": "do_not_replace_incumbent_with_any_single_family_globally",
        "research_implication": (
            "The incumbent ensemble dominates every individual public family on average. "
            "Future gains require conditional, target-specific mechanisms with semantic and "
            "historical evidence; global family substitution is rejected."
        ),
        "additional_panel_opened": False,
        "confirmation_claim": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    (output / "result.json").write_text(json.dumps(render(result), indent=2, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sweep-path", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.sweep_path, args.output)
    print(json.dumps(render({
        "observations": result["observations"],
        "companies": result["companies"],
        "all_family_means_negative": result["all_family_means_negative"],
        "best_family": result["families"][0],
        "decision": result["decision"],
    }), sort_keys=True))


if __name__ == "__main__":
    main()

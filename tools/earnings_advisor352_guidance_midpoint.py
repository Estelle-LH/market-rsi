"""Test one frozen, auditable guidance-midpoint mechanism for Digi T004."""

from __future__ import annotations

import argparse
from decimal import Decimal as D, ROUND_HALF_UP
import importlib
import json
from pathlib import Path
import platform
import re
import sys

from earnings_advisor330_discovery import _score_summary, _write
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_guidance_midpoint_v1"
COMPANY_ID = "CIK0000854775"
TARGET_ID = "T004"
TARGET_TITLE = "Adjusted EBITDA for the three months ended December 31, 2025"
GUIDANCE_PATTERN = re.compile(r"Adjusted EBITDA growing even faster at\s+(\d+)-(\d+)%")


def extract_growth_range(events):
    matches = []
    for event in events:
        match = GUIDANCE_PATTERN.search(event.get("text", ""))
        if match:
            matches.append((D(match.group(1)), D(match.group(2)), event))
    if len(matches) != 1:
        raise ValueError("Expected one exact Adjusted EBITDA growth range")
    low, high, event = matches[0]
    if not D(0) < low <= high < D(100):
        raise ValueError("Invalid guidance range")
    return low, high, event


def prior_same_quarter(observations):
    rows = [row for row in observations
            if row.get("measure") == "Adjusted EBITDA"
            and row.get("months") == 3
            and row.get("historical_period_end") == "2024-12-31"
            and row.get("reported_scale") == "thousand"]
    if len(rows) != 1:
        raise ValueError("Expected one exact prior-year same-quarter observation")
    return D(rows[0]["normalized_number"]), rows[0]


def midpoint_forecast(prior_value, low_percent, high_percent, rounding_multiple=D("1000")):
    midpoint = (D(low_percent) + D(high_percent)) / D(2)
    raw = D(prior_value) * (D(1) + midpoint / D(100))
    rounded = (raw / rounding_multiple).quantize(D(1), rounding=ROUND_HALF_UP) * rounding_multiple
    return midpoint, raw, rounded


def score_candidate(coauthor, bundle, parent, value):
    candidate = apply_atomic(parent, {
        "company_id": COMPANY_ID,
        "target_id": TARGET_ID,
        "candidate_value": format(value, "f"),
    })
    parent_scores = coauthor.scores(bundle, parent)
    candidate_scores = coauthor.scores(bundle, candidate)
    return candidate, _score_summary(parent_scores, candidate_scores, parent, candidate)


def run(package, bundle, filing_packets_path, prediction_parent_path,
        strict_parent_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    filing_packets_path = Path(filing_packets_path).resolve()
    prediction_parent_path = Path(prediction_parent_path).resolve()
    strict_parent_path = Path(strict_parent_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    packets = read(filing_packets_path)
    packet = packets[COMPANY_ID][TARGET_ID]
    if packet["standard"]["title"] != TARGET_TITLE:
        raise ValueError("Target semantic contract changed")
    low, high, guidance_event = extract_growth_range(packet["events"])
    prior, prior_row = prior_same_quarter(packet["facts"]["historical_observations"])
    midpoint, raw_forecast, rounded_forecast = midpoint_forecast(prior, low, high)
    if rounded_forecast != D("30000"):
        raise ValueError("Frozen guidance rule no longer produces 30000")

    prediction_parent = read(prediction_parent_path)
    strict_parent = read(strict_parent_path)
    lock = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "mechanism": "prior_same_quarter_times_explicit_guidance_midpoint_rounded_to_1m",
        "company_id": COMPANY_ID,
        "target_id": TARGET_ID,
        "prior_same_quarter_usd_thousands": format(prior, "f"),
        "guidance_low_percent": format(low, "f"),
        "guidance_high_percent": format(high, "f"),
        "guidance_midpoint_percent": format(midpoint, "f"),
        "raw_forecast_usd_thousands": format(raw_forecast, "f"),
        "frozen_candidate_usd_thousands": format(rounded_forecast, "f"),
        "guidance_scope_caveat": "annual company guidance used as a same-quarter growth proxy",
        "filing_packets_sha256": sha256(filing_packets_path),
        "guidance_filing": guidance_event["filing"],
        "guidance_filing_sha256": guidance_event["filing_sha256"],
        "prior_filing": prior_row["filing"],
        "evaluation_scope": "reused_panel_single_mechanism_discovery",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        prediction_candidate, prediction_score = score_candidate(
            coauthor, bundle, prediction_parent, rounded_forecast)
        strict_candidate, strict_score = score_candidate(
            coauthor, bundle, strict_parent, rounded_forecast)
    finally:
        sys.path.pop(0)

    prediction_binding = _write(output, "candidates/prediction-plus-guidance.json", prediction_candidate)
    strict_binding = _write(output, "candidates/strict-plus-guidance.json", strict_candidate)
    result = {
        "schema": SCHEMA,
        "stage": "guidance_midpoint_complete",
        "source_commit": source_commit,
        "pre_score_lock": lock,
        "mechanism": {
            "company_id": COMPANY_ID,
            "target_id": TARGET_ID,
            "prior_same_quarter_usd_thousands": format(prior, "f"),
            "guidance_range_percent": [format(low, "f"), format(high, "f")],
            "guidance_midpoint_percent": format(midpoint, "f"),
            "raw_forecast_usd_thousands": format(raw_forecast, "f"),
            "rounded_forecast_usd_thousands": format(rounded_forecast, "f"),
            "scope_caveat": "annual company guidance used as a same-quarter growth proxy",
        },
        "prediction_parent_result": {
            "candidate": prediction_binding,
            "score": prediction_score,
        },
        "strict_parent_result": {
            "candidate": strict_binding,
            "score": strict_score,
        },
        "decision": "retain_as_auditable_forward_guidance_discovery",
        "evaluation_scope": "reused_panel_single_mechanism_discovery",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "filing_packets_path", "prediction_parent_path",
                 "strict_parent_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.filing_packets_path,
                 args.prediction_parent_path, args.strict_parent_path,
                 args.output, args.source_commit)
    print(json.dumps({
        "mechanism": result["mechanism"],
        "prediction_score": result["prediction_parent_result"]["score"],
        "strict_score": result["strict_parent_result"]["score"],
        "decision": result["decision"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()

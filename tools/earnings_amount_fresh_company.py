"""Amount-consistency forecast turn for the Round18 fresh-search harness.

Search planning, hit selection, filing access, and portable revision remain in
the frozen advisor package.  This module changes only the final model task by
adding public forecast-family aggregates and an explicit amount-consistency
decision rule.
"""

from __future__ import annotations

from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
from statistics import median


PROFILE = "amount_consistency_v1"
FINAL = """Forecast the five requested financial figures as of the given filing cutoff. You have original text returned from specific locations you selected, including table headings, earlier same-model estimates, independently documented issuer developments, and public forecast-family aggregates. Treat every family estimate as a prior, not as truth. Rebuild period, unit and business scope before changing a number. For an amount target, move materially away from the earlier estimate only when a direct SEC observation matches the requested entity, measure, period and unit, and the evidence-implied direction agrees with the cross-family median direction. Otherwise retain or strongly shrink toward the earlier estimate. Stay within the public family range unless a matching actual result or precise metric-and-period guidance justifies leaving it. For rates and other non-amount targets, apply the same period/unit discipline without inventing an arithmetic identity. Guidance describes a scenario. Return only JSON {"predictions":[{"target_id":"T001","predicted_value":"a numeric point estimate"}]} with all five estimates in requested units."""
PROMPT_SHA256 = hashlib.sha256(FINAL.encode()).hexdigest()

_adaptive = None
_payload = None
_decode = None
_companies = None


def _centers(target):
    centers = {}
    for name, draws in target["families"].items():
        values = [D(str(value)) for value in draws]
        if not values or any(not value.is_finite() for value in values):
            raise ValueError("Finite public forecast-family values required")
        centers[name] = median(values)
    ordered = sorted(centers.values())
    middle = median(ordered)
    lower = median(ordered[:len(ordered) // 2])
    upper = median(ordered[(len(ordered) + 1) // 2:])
    return {
        "family_centers": {name: format(value, "f") for name, value in sorted(centers.items())},
        "cross_family_median": format(middle, "f"),
        "cross_family_q25": format(lower, "f"),
        "cross_family_q75": format(upper, "f"),
        "cross_family_min": format(ordered[0], "f"),
        "cross_family_max": format(ordered[-1], "f"),
    }


def configure(package):
    global _adaptive, _payload, _decode, _companies
    package = Path(package).resolve()
    search = package / "fresh_search"
    if not search.is_dir():
        raise FileNotFoundError(search)
    import sys
    if str(search) not in sys.path:
        sys.path.insert(0, str(search))
    import adaptive_search
    from company_review import decode
    from source_reader import payload
    fixed = json.loads((package / "fixed-inputs.json").read_bytes())
    companies = fixed.get("companies")
    if not isinstance(companies, dict) or len(companies) != 25:
        raise ValueError("Exact public 25-company inputs required")
    _adaptive, _payload, _decode, _companies = adaptive_search, payload, decode, companies
    adaptive_search.run = run
    return {"profile": PROFILE, "prompt_sha256": PROMPT_SHA256}


def run(index, packets, rates, respond):
    if any(value is None for value in (_adaptive, _payload, _decode, _companies)):
        raise RuntimeError("Amount profile must be configured before execution")
    questions = _adaptive.question_list(packets)
    ciks = {question["cik"] for question in questions.values()}
    if len(questions) != 5 or len(ciks) != 1:
        raise ValueError("Expected one issuer and five public questions")
    cik = next(iter(ciks))
    if cik not in _companies or set(questions) != set(_companies[cik]):
        raise ValueError("Public forecast-family inputs differ from questions")

    planned = respond("plan", _payload(_adaptive.PLAN, {"questions": questions}, rates))
    words = _adaptive.queries(planned, questions)
    hits, searched = _adaptive.candidates(index, words, questions)
    picked = respond("select", _payload(
        _adaptive.PICK,
        {"questions": questions, "queries": searched, "search_hits": hits}, rates))
    ids = _adaptive.selections(picked, hits)
    opened = {target: {item: index.open(hits[target][item]) for item in ids[target]}
              for target in questions}
    materials = {}
    for target, packet in packets.items():
        fixed = _companies[cik][target]
        materials[target] = {
            "question": questions[target],
            "target_kind": fixed["kind"],
            "public_forecast_family_context": _centers(fixed),
            "opened_filing_ranges": opened[target],
            "earlier_estimate": packet["spread"]["baseline_point"],
            "issuer_developments": packet["events"],
            "matching_historical_observations": packet["facts"],
            "period_guidance": packet["outlook"],
            "fiscal_bridge": packet["bridge"],
        }
    raw = respond("forecast", _payload(FINAL, materials, rates))
    if _adaptive.parsed(raw):
        try:
            values = _decode(raw, sorted(questions)); origin = "model"
        except (ValueError, TypeError, KeyError, OverflowError, AssertionError):
            values = {}; origin = "consensus"
    else:
        values = {}; origin = "consensus"
    rows = [{"target_id": target,
             "predicted_value": values.get(target, packets[target]["spread"]["baseline_point"])}
            for target in sorted(questions)]
    return {"predictions": rows}, {
        "queries": searched, "selected": ids, "opened": opened, "origin": origin,
        "research_profile": PROFILE, "research_prompt_sha256": PROMPT_SHA256,
    }

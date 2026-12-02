"""Discrete public forecast-family selector for a 25-company Discovery run."""

from __future__ import annotations

from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
from statistics import median


PROFILE = "family_selector_v1"
PLAN = """For each of five financial targets, compare the supplied frozen public forecast-family centers with the parent estimate. Shortlist at most three family names that are plausible for the exact metric, period and unit. Do not invent values and do not use outside knowledge. Return only JSON {"shortlist":{"T001":["family_name"]}} for all five targets."""
VERIFY = """Verify the proposed forecast-family shortlist against only the supplied public historical observations, issuer developments, guidance and fiscal bridge. For each target, select at most one shortlisted family only when the public material directly supports its direction relative to the parent for the exact entity, metric, period and unit; otherwise select parent. Use only short evidence tags, not hidden reasoning. Return only JSON {"verification":{"T001":{"eligible":true,"selected_anchor":"family_name","tags":["period_match","unit_match","direction_support"]}}} for all five targets."""
FINAL = """Make the final discrete selection for all five targets. You may choose only parent or the single anchor accepted by verification. Prefer parent when support is incomplete. Do not calculate a new number and do not use outside knowledge. Return only JSON {"selection":{"T001":"parent"}} for all five targets."""
PROMPT_SHA256 = hashlib.sha256((PLAN + "\n" + VERIFY + "\n" + FINAL).encode()).hexdigest()
ALLOWED_TAGS = {"period_match", "unit_match", "direction_support", "scope_match", "guidance_match"}

_package = None
_companies = None
_packets = None
_payload = None
_parsed = None


def _centers(target):
    return {name: median(D(str(value)) for value in draws)
            for name, draws in target["families"].items()}


def _question(packet):
    return {key: packet["standard"][key]
            for key in ("cik", "cutoff", "target_id", "title", "unit")}


def _shortlists(raw, target_ids, centers, parent):
    obj = _parsed(raw).get("shortlist")
    obj = obj if isinstance(obj, dict) else {}
    result = {}
    for target_id in target_ids:
        values = obj.get(target_id)
        values = values if isinstance(values, list) else []
        valid = list(dict.fromkeys(value for value in values
                                   if isinstance(value, str) and value in centers[target_id]))[:3]
        if not valid:
            valid = [name for name, _value in sorted(
                centers[target_id].items(),
                key=lambda item: (abs(item[1] - parent[target_id]), item[0]))[:3]]
        result[target_id] = valid
    return result


def _verification(raw, target_ids, shortlists):
    obj = _parsed(raw).get("verification")
    obj = obj if isinstance(obj, dict) else {}
    result = {}
    for target_id in target_ids:
        row = obj.get(target_id)
        row = row if isinstance(row, dict) else {}
        eligible = row.get("eligible") is True
        anchor = row.get("selected_anchor")
        tags = row.get("tags")
        tags = tags if isinstance(tags, list) else []
        tags = list(dict.fromkeys(tag for tag in tags
                                  if isinstance(tag, str) and tag in ALLOWED_TAGS))
        if not eligible or anchor not in shortlists[target_id] or not {"period_match", "unit_match"} <= set(tags):
            eligible, anchor = False, "parent"
        result[target_id] = {"eligible": eligible, "selected_anchor": anchor, "tags": tags}
    return result


def _selections(raw, target_ids, verification):
    obj = _parsed(raw).get("selection")
    obj = obj if isinstance(obj, dict) else {}
    result = {}
    for target_id in target_ids:
        accepted = verification[target_id]["selected_anchor"]
        chosen = obj.get(target_id)
        result[target_id] = chosen if verification[target_id]["eligible"] and chosen == accepted else "parent"
    return result


def fresh_company(bundle, cik, baseline_record, respond, *, seen_rows=None):
    del bundle, seen_rows
    if any(value is None for value in (_package, _companies, _packets, _payload, _parsed)):
        raise RuntimeError("Family selector must be configured before execution")
    if cik not in _companies or cik not in _packets:
        raise ValueError("Unknown frozen company")
    target_ids = sorted(_companies[cik])
    parent = {row["target_id"]: D(str(row["predicted_value"]))
              for row in baseline_record["predictions"]}
    if set(parent) != set(target_ids) or any(not value.is_finite() for value in parent.values()):
        raise ValueError("Exact finite five-target parent required")
    centers = {target_id: _centers(_companies[cik][target_id]) for target_id in target_ids}
    public = {}
    for target_id in target_ids:
        packet = _packets[cik][target_id]
        public[target_id] = {
            "question": _question(packet),
            "target_kind": _companies[cik][target_id]["kind"],
            "parent_estimate": format(parent[target_id], "f"),
            "family_centers": {name: format(value, "f")
                               for name, value in sorted(centers[target_id].items())},
            "historical_observations": packet["facts"],
            "issuer_developments": packet["events"],
            "period_guidance": packet["outlook"],
            "fiscal_bridge": packet["bridge"],
        }
    planned = respond("plan", _payload(PLAN, {"targets": public},
                                       {"api_model": "gpt-6.1-sol", "effort": "max"}))
    shortlist = _shortlists(planned, target_ids, centers, parent)
    checked = respond("select", _payload(VERIFY, {"targets": public, "shortlist": shortlist},
                                         {"api_model": "gpt-6.1-sol", "effort": "max"}))
    verification = _verification(checked, target_ids, shortlist)
    final = respond("forecast", _payload(FINAL, {
        "targets": {target_id: {
            "question": public[target_id]["question"],
            "parent_estimate": public[target_id]["parent_estimate"],
            "family_centers": public[target_id]["family_centers"],
        } for target_id in target_ids},
        "verification": verification,
    }, {"api_model": "gpt-6.1-sol", "effort": "max"}))
    selections = _selections(final, target_ids, verification)
    predictions = []
    for target_id in target_ids:
        anchor = selections[target_id]
        value = parent[target_id] if anchor == "parent" else centers[target_id][anchor]
        predictions.append({"target_id": target_id, "predicted_value": format(value, "f")})
    return {"predictions": predictions}, {
        "research_profile": PROFILE,
        "research_prompt_sha256": PROMPT_SHA256,
        "shortlist": shortlist,
        "verification": verification,
        "selection": selections,
        "origin": "discrete_public_family_selector",
    }


def configure(package, fresh_module):
    global _package, _companies, _packets, _payload, _parsed
    package = Path(package).resolve()
    fixed = package / "fixed-inputs.json"
    packets = package / "filing-packets.json"
    search = package / "fresh_search"
    if not fixed.is_file() or not packets.is_file() or not search.is_dir():
        raise FileNotFoundError("Frozen advisor package is incomplete")
    import sys
    if str(search) not in sys.path:
        sys.path.insert(0, str(search))
    from adaptive_search import parsed
    from source_reader import payload
    _package = package
    _companies = json.loads(fixed.read_bytes())["companies"]
    _packets = json.loads(packets.read_bytes())
    if len(_companies) != 25 or set(_companies) != set(_packets):
        raise ValueError("Exact public 25-company package required")
    _payload, _parsed = payload, parsed
    fresh_module.fresh_company = fresh_company
    return {"profile": PROFILE, "prompt_sha256": PROMPT_SHA256}

"""Build bounded direct-value candidates from already opened public spans.

This module does not choose a prediction.  It reduces proof-construction load
by extracting only values whose span contains the requested year, explicit
unit information, and words from the requested metric.  The unchanged
verified-amount boundary must still approve any later model selection.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re


YEAR = re.compile(r"\b20\d{2}\b")
TOKEN = re.compile(r"[a-z][a-z0-9]+")
NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.])(?P<open>\()?\s*(?P<sign>[-+]?)\s*(?P<dollar>\$)?\s*"
    r"(?P<number>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<scale>thousand|million|billion)?\s*(?P<percent>%|percent|percentage)?\s*"
    r"(?P<close>\))?",
    re.IGNORECASE,
)
GLOBAL_SCALE = re.compile(r"(?:in|amounts? in|\$ in)\s+(thousands?|millions?|billions?)",
                          re.IGNORECASE)
METRIC_SPLIT = re.compile(r"\b(?:for|as of|during|at)\b", re.IGNORECASE)
STOP = {
    "and", "the", "for", "from", "with", "ended", "ending", "months", "month",
    "quarter", "quarters", "year", "years", "fiscal", "three", "six", "nine",
    "twelve", "period", "date", "december", "september", "june", "march",
    "january", "february", "april", "may", "july", "august", "october",
    "november", "company", "total", "amount", "percentage", "percent",
    "dollars", "dollar", "usd", "thousands", "millions", "billions",
}
SCALE = {None: Decimal(1), "thousand": Decimal(1_000),
         "million": Decimal(1_000_000), "billion": Decimal(1_000_000_000)}


def _metric_terms(title):
    prefix = METRIC_SPLIT.split(title, maxsplit=1)[0]
    return {token for token in TOKEN.findall(prefix.lower())
            if token not in STOP and not YEAR.fullmatch(token)}


def _target_mode(unit):
    value = unit.lower()
    if "basis point" in value:
        return "bps"
    if any(word in value for word in ("percent", "percentage", "rate", "%")):
        return "percent"
    if "share" in value and any(word in value for word in ("dollar", "usd", "$")):
        return "per_share"
    if any(word in value for word in ("dollar", "usd", "$")):
        return "amount"
    return "count"


def _scale_name(value):
    value = value.lower().rstrip("s")
    return value if value in {"thousand", "million", "billion"} else None


def _target_scale(unit):
    value = unit.lower()
    for name in ("billion", "million", "thousand"):
        if name in value:
            return SCALE[name]
    return Decimal(1)


def _decimal(match):
    try:
        value = Decimal(match.group("number").replace(",", ""))
    except InvalidOperation:
        return None
    if match.group("sign") == "-" or (match.group("open") and match.group("close")):
        value = -value
    return value


def _candidate_value(match, text, unit, mode):
    value = _decimal(match)
    if value is None:
        return None
    raw_integer = value.copy_abs() == value.copy_abs().to_integral_value()
    if raw_integer and Decimal(2000) <= value.copy_abs() <= Decimal(2099):
        return None
    percent = match.group("percent")
    tail = text[match.end():match.end() + 32].lower()
    if mode == "percent":
        return value if percent else None
    if mode == "bps":
        return value if "basis point" in tail else None

    explicit_scale = _scale_name(match.group("scale")) if match.group("scale") else None
    global_match = GLOBAL_SCALE.search(text)
    global_scale = _scale_name(global_match.group(1)) if global_match else None
    if mode in {"amount", "per_share"}:
        if percent:
            return None
        if not match.group("dollar") and explicit_scale is None and global_scale is None:
            return None
        source_scale = SCALE[explicit_scale or global_scale]
        if source_scale != _target_scale(unit):
            return None
        return value
    if mode == "count":
        if percent or match.group("dollar"):
            return None
        if explicit_scale is None and global_scale is None and not raw_integer:
            return None
        source_scale = SCALE[explicit_scale or global_scale]
        if source_scale != _target_scale(unit):
            return None
        return value
    return None


def build_direct_candidates(*, question, opened, limit=8):
    fields = {"cik", "cutoff", "target_id", "title", "unit"}
    if not isinstance(question, dict) or set(question) != fields:
        raise ValueError("Exact public question required")
    if not isinstance(opened, dict) or type(limit) is not int or not 1 <= limit <= 32:
        raise ValueError("Opened evidence and bounded limit required")
    years = set(YEAR.findall(question["title"]))
    terms = _metric_terms(question["title"])
    required_overlap = min(2, len(terms))
    mode = _target_mode(question["unit"])
    result = []
    seen = set()
    for evidence_id, spans in sorted(opened.items()):
        if not isinstance(evidence_id, str) or not isinstance(spans, list):
            continue
        for span_index, span in enumerate(spans):
            text = span.get("text") if isinstance(span, dict) else None
            if not isinstance(text, str):
                continue
            if years and not years.intersection(YEAR.findall(text)):
                continue
            text_terms = set(TOKEN.findall(text.lower()))
            overlap = sorted(terms.intersection(text_terms))
            if len(overlap) < required_overlap:
                continue
            for match in NUMBER.finditer(text):
                value = _candidate_value(match, text, question["unit"], mode)
                if value is None or not value.is_finite():
                    continue
                formatted = format(value, "f")
                key = (evidence_id, formatted)
                if key in seen:
                    continue
                seen.add(key)
                result.append({
                    "evidence_id": evidence_id,
                    "value": formatted,
                    "operation": "direct",
                    "matched_metric_terms": overlap,
                    "span_index": span_index,
                })
    result.sort(key=lambda row: (-len(row["matched_metric_terms"]), row["evidence_id"],
                                 Decimal(row["value"]), row["span_index"]))
    return result[:limit]

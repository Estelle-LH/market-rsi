"""Machine-verified public amount revisions for the Round18 live harness.

The model may propose a numeric revision, but it cannot directly write the
candidate.  Every changed amount must cite opened public filing evidence and
provide arithmetic that the deterministic verifier can reproduce.  Any
missing, malformed, or unverifiable proof preserves the exact 3.80 parent.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import earnings_verified_amount_proof as proof_verifier


PROFILE = "verified_amount_proof_v1"
FINAL = """Decide whether each of the five parent estimates can be revised using only the opened public filing ranges. For a target whose target_kind is not amount, retain the parent. For an amount target, revise only when one to four numbers explicitly present in the opened evidence reproduce the proposed value with direct, sum, difference, ratio, or product arithmetic and the cited evidence mentions the requested period when the title contains a year. Never use an uncited number, outside knowledge, a family estimate, or hidden reasoning. When proof is incomplete, retain the exact parent. Return only JSON {"decisions":[{"target_id":"T001","action":"retain_parent","predicted_value":"the exact parent decimal string","proof":null}]} for all five targets. A revision proof must be exactly {"cik":"question cik","title":"exact question title","unit":"exact question unit","operation":"direct|sum|difference|ratio|product","operands":[{"evidence_id":"an actually opened evidence ID","value":"a decimal string visibly present in that evidence"}]}."""
PROMPT_SHA256 = hashlib.sha256(FINAL.encode()).hexdigest()

_adaptive = None
_payload = None
_companies = None


def _question(packet):
    return {key: packet["standard"][key]
            for key in ("cik", "cutoff", "target_id", "title", "unit")}


def _model_decisions(raw, target_ids, parent):
    """Return one fail-closed decision per target plus parse diagnostics."""
    parsed = _adaptive.parsed(raw)
    rows = parsed.get("decisions") if isinstance(parsed, dict) else None
    rows = rows if isinstance(rows, list) else []
    grouped = {}
    for row in rows:
        if isinstance(row, dict) and row.get("target_id") in target_ids:
            grouped.setdefault(row["target_id"], []).append(row)
    decisions = {}
    diagnostics = {}
    for target_id in target_ids:
        candidates = grouped.get(target_id, [])
        if len(candidates) == 1:
            decisions[target_id] = candidates[0]
            diagnostics[target_id] = "ONE_MODEL_DECISION"
        else:
            decisions[target_id] = {
                "target_id": target_id,
                "action": "retain_parent",
                "predicted_value": str(parent[target_id]),
                "proof": None,
            }
            diagnostics[target_id] = (
                "MISSING_MODEL_DECISION" if not candidates else "DUPLICATE_MODEL_DECISION")
    return decisions, diagnostics


def configure(package):
    global _adaptive, _payload, _companies
    package = Path(package).resolve()
    search = package / "fresh_search"
    if not search.is_dir():
        raise FileNotFoundError(search)
    import sys
    if str(search) not in sys.path:
        sys.path.insert(0, str(search))
    import adaptive_search
    from source_reader import payload
    fixed = json.loads((package / "fixed-inputs.json").read_bytes())
    companies = fixed.get("companies")
    if not isinstance(companies, dict) or len(companies) != 25:
        raise ValueError("Exact public 25-company inputs required")
    _adaptive, _payload, _companies = adaptive_search, payload, companies
    adaptive_search.run = run
    return {"profile": PROFILE, "prompt_sha256": PROMPT_SHA256}


def run(index, packets, rates, respond):
    if any(value is None for value in (_adaptive, _payload, _companies)):
        raise RuntimeError("Verified amount profile must be configured before execution")
    questions = _adaptive.question_list(packets)
    ciks = {question["cik"] for question in questions.values()}
    if len(questions) != 5 or len(ciks) != 1:
        raise ValueError("Expected one issuer and five public questions")
    cik = next(iter(ciks))
    if cik not in _companies or set(questions) != set(_companies[cik]):
        raise ValueError("Public fixed inputs differ from questions")

    planned = respond("plan", _payload(_adaptive.PLAN, {"questions": questions}, rates))
    words = _adaptive.queries(planned, questions)
    hits, searched = _adaptive.candidates(index, words, questions)
    picked = respond("select", _payload(
        _adaptive.PICK,
        {"questions": questions, "queries": searched, "search_hits": hits}, rates))
    ids = _adaptive.selections(picked, hits)
    opened = {target: {item: index.open(hits[target][item]) for item in ids[target]}
              for target in questions}
    parent = {target: str(packets[target]["spread"]["baseline_point"])
              for target in questions}
    materials = {}
    for target, packet in packets.items():
        materials[target] = {
            "question": _question(packet),
            "target_kind": _companies[cik][target]["kind"],
            "parent_estimate": parent[target],
            "opened_filing_ranges": opened[target],
        }
    raw = respond("forecast", _payload(FINAL, {"targets": materials}, rates))
    decisions, parse_diagnostics = _model_decisions(raw, sorted(questions), parent)
    normalized_questions = {target: _question(packets[target]) for target in questions}
    values, proof_audit = proof_verifier.apply_verified_decisions(
        questions=normalized_questions, parent=parent, opened=opened, decisions=decisions)
    predictions = [{"target_id": target, "predicted_value": values[target]}
                   for target in sorted(questions)]
    return {"predictions": predictions}, {
        "queries": searched,
        "selected": ids,
        "opened": opened,
        "decision_parse": parse_diagnostics,
        "proof_verification": proof_audit,
        "accepted_revision_count": sum(row["accepted"] for row in proof_audit.values()),
        "origin": "machine_verified_public_amount_proof",
        "research_profile": PROFILE,
        "research_prompt_sha256": PROMPT_SHA256,
    }

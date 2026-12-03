"""Parent-or-bounded-candidate selection over opened public filing spans."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import earnings_public_amount_candidates as candidate_builder
import earnings_verified_amount_proof as proof_verifier


PROFILE = "bounded_direct_candidate_v1"
FINAL = """For each target, choose either parent or exactly one supplied candidate_id. Candidates were extracted mechanically from opened public filing spans and match the requested year, metric words and unit scale, but they are not automatically the correct forecast. Select a candidate only when its cited opened text directly answers the exact entity, metric, period and unit in the question as of the cutoff. Do not calculate a new value, combine candidates, use outside knowledge, or select a historical/comparative number for a future target. Prefer parent whenever identity or temporal meaning is incomplete. Return only JSON {"selection":{"T001":"parent","T002":"C01"}} for all five targets."""
PROMPT_SHA256 = hashlib.sha256(FINAL.encode()).hexdigest()

_adaptive = None
_payload = None
_companies = None


def _question(packet):
    return {key: packet["standard"][key]
            for key in ("cik", "cutoff", "target_id", "title", "unit")}


def _numbered_candidates(question, opened):
    rows = candidate_builder.build_direct_candidates(question=question, opened=opened)
    return [{"candidate_id": f"C{index:02d}", **row}
            for index, row in enumerate(rows, 1)]


def _selections(raw, target_ids, candidates):
    parsed = _adaptive.parsed(raw)
    obj = parsed.get("selection") if isinstance(parsed, dict) else None
    obj = obj if isinstance(obj, dict) else {}
    result = {}
    for target_id in target_ids:
        allowed = {row["candidate_id"] for row in candidates[target_id]}
        chosen = obj.get(target_id)
        result[target_id] = chosen if chosen in allowed else "parent"
    return result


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
        raise RuntimeError("Bounded direct profile must be configured before execution")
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
    normalized_questions = {target: _question(packets[target]) for target in questions}
    parent = {target: str(packets[target]["spread"]["baseline_point"])
              for target in questions}
    candidates = {target: _numbered_candidates(normalized_questions[target], opened[target])
                  for target in questions}
    materials = {}
    for target in sorted(questions):
        materials[target] = {
            "question": normalized_questions[target],
            "parent_estimate": parent[target],
            "candidates": candidates[target],
            "opened_filing_ranges": opened[target],
        }
    raw = respond("forecast", _payload(FINAL, {"targets": materials}, rates))
    selections = _selections(raw, sorted(questions), candidates)
    decisions = {}
    for target in sorted(questions):
        chosen = selections[target]
        if chosen == "parent":
            decisions[target] = {"target_id": target, "action": "retain_parent",
                                 "predicted_value": parent[target], "proof": None}
            continue
        row = next(item for item in candidates[target] if item["candidate_id"] == chosen)
        if row["value"] == parent[target]:
            decisions[target] = {"target_id": target, "action": "retain_parent",
                                 "predicted_value": parent[target], "proof": None}
            continue
        question = normalized_questions[target]
        decisions[target] = {
            "target_id": target,
            "action": "revise",
            "predicted_value": row["value"],
            "proof": {
                "cik": question["cik"], "title": question["title"],
                "unit": question["unit"], "operation": "direct",
                "operands": [{"evidence_id": row["evidence_id"], "value": row["value"]}],
            },
        }
    values, proof_audit = proof_verifier.apply_verified_decisions(
        questions=normalized_questions, parent=parent, opened=opened, decisions=decisions)
    predictions = [{"target_id": target, "predicted_value": values[target]}
                   for target in sorted(questions)]
    return {"predictions": predictions}, {
        "queries": searched,
        "selected_evidence": ids,
        "opened": opened,
        "bounded_candidates": candidates,
        "model_selection": selections,
        "proof_verification": proof_audit,
        "candidate_count": sum(map(len, candidates.values())),
        "accepted_revision_count": sum(row["accepted"] for row in proof_audit.values()),
        "origin": "model_selected_bounded_direct_public_candidate",
        "research_profile": PROFILE,
        "research_prompt_sha256": PROMPT_SHA256,
    }

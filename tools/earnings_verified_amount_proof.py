"""Fail-closed verifier for public numeric forecast revision proofs."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re


OPERATIONS = {"direct", "sum", "difference", "ratio", "product"}
NUMBER = re.compile(r"(?<![A-Za-z0-9_.])\(?[-+]?\$?\d[\d,]*(?:\.\d+)?\)?")
YEAR = re.compile(r"\b20\d{2}\b")


def _decimal(value, label):
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a decimal string")
    try:
        result = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{label} must be a decimal string") from None
    if not result.is_finite():
        raise ValueError(f"{label} must be finite")
    return result


def _text_numbers(text):
    result = set()
    for match in NUMBER.findall(text):
        token = match.replace("$", "").replace(",", "")
        negative = token.startswith("(") and token.endswith(")")
        token = token.strip("()")
        try:
            value = Decimal(token)
        except InvalidOperation:
            continue
        result.add(-value if negative else value)
    return result


def _calculate(operation, values):
    if operation == "direct":
        if len(values) != 1:
            raise ValueError("Direct proof requires one operand")
        return values[0]
    if operation == "difference":
        if len(values) != 2:
            raise ValueError("Difference proof requires two operands")
        return values[0] - values[1]
    if operation == "ratio":
        if len(values) != 2 or values[1] == 0:
            raise ValueError("Ratio proof requires two operands and nonzero denominator")
        return values[0] / values[1]
    if operation == "sum":
        if len(values) < 2:
            raise ValueError("Sum proof requires at least two operands")
        return sum(values, Decimal(0))
    if operation == "product":
        if len(values) < 2:
            raise ValueError("Product proof requires at least two operands")
        result = Decimal(1)
        for value in values:
            result *= value
        return result
    raise ValueError("Unknown proof operation")


def verify_target(*, question, parent_value, opened, decision):
    """Return the verified revised value or the exact parent on any abstention.

    Invalid revision proofs raise instead of silently accepting a value. A
    caller may convert that failure to parent retention at its outer boundary.
    """
    question_fields = {"cik", "cutoff", "target_id", "title", "unit"}
    if not isinstance(question, dict) or set(question) != question_fields:
        raise ValueError("Exact public question required")
    parent = _decimal(str(parent_value), "parent value")
    decision_fields = {"target_id", "action", "predicted_value", "proof"}
    if not isinstance(decision, dict) or set(decision) != decision_fields:
        raise ValueError("Exact proof decision required")
    if decision["target_id"] != question["target_id"]:
        raise ValueError("Proof target differs")
    predicted = _decimal(decision["predicted_value"], "predicted value")
    if decision["action"] == "retain_parent":
        if decision["proof"] is not None or predicted != parent:
            raise ValueError("Parent retention must preserve the exact parent")
        return format(parent, "f")
    if decision["action"] != "revise":
        raise ValueError("Unknown proof action")
    proof = decision["proof"]
    proof_fields = {"cik", "title", "unit", "operation", "operands"}
    if not isinstance(proof, dict) or set(proof) != proof_fields:
        raise ValueError("Exact revision proof required")
    for field in ("cik", "title", "unit"):
        if proof[field] != question[field]:
            raise ValueError(f"Proof {field} differs from the public question")
    operation = proof["operation"]
    if operation not in OPERATIONS:
        raise ValueError("Unknown proof operation")
    if not isinstance(opened, dict) or not opened:
        raise ValueError("Opened public evidence required")
    operands = proof["operands"]
    if not isinstance(operands, list) or not operands or len(operands) > 4:
        raise ValueError("One to four proof operands required")
    values = []
    evidence_text = []
    for operand in operands:
        if not isinstance(operand, dict) or set(operand) != {"evidence_id", "value"}:
            raise ValueError("Exact proof operand required")
        evidence_id = operand["evidence_id"]
        if evidence_id not in opened or not isinstance(opened[evidence_id], list):
            raise ValueError("Proof cites evidence that was not opened")
        value = _decimal(operand["value"], "operand value")
        texts = [span.get("text") for span in opened[evidence_id]
                 if isinstance(span, dict) and isinstance(span.get("text"), str)]
        if not texts or not any(value in _text_numbers(text) for text in texts):
            raise ValueError("Proof operand is absent from its opened evidence")
        values.append(value)
        evidence_text.extend(texts)
    expected_years = set(YEAR.findall(question["title"]))
    if expected_years and not expected_years.intersection(YEAR.findall(" ".join(evidence_text))):
        raise ValueError("Opened evidence does not mention the requested period year")
    if _calculate(operation, values) != predicted:
        raise ValueError("Proof arithmetic does not equal the proposed value")
    return format(predicted, "f")


def apply_verified_decisions(*, questions, parent, opened, decisions):
    if not (isinstance(questions, dict) and questions.keys() == parent.keys()
            and questions.keys() == opened.keys() and questions.keys() == decisions.keys()):
        raise ValueError("Target sets must match exactly")
    output = {}
    audit = {}
    for target in questions:
        try:
            value = verify_target(
                question=questions[target], parent_value=parent[target],
                opened=opened[target], decision=decisions[target],
            )
            accepted = decisions[target]["action"] == "revise"
            reason = "VERIFIED_REVISION" if accepted else "MODEL_ABSTAINED"
        except (ValueError, KeyError, TypeError) as error:
            value = format(_decimal(str(parent[target]), "parent value"), "f")
            accepted = False
            reason = "PROOF_REJECTED:" + str(error)
        output[target] = value
        audit[target] = {"accepted": accepted, "reason": reason}
    return output, audit

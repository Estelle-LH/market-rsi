import unittest

from earnings_verified_amount_proof import apply_verified_decisions, verify_target


QUESTION = {
    "cik": "CIK0000000001",
    "cutoff": "2026-02-01",
    "target_id": "T001",
    "title": "Example expense for the year ended December 31, 2025",
    "unit": "USD in thousands",
}
OPENED = {
    "T001.1": [{"text": "For the year ended December 31, 2025 expense was $1,200."}],
    "T001.2": [{"text": "For 2025, component B was 200."}],
}


def decision(action="revise", value="1000", operation="difference", operands=None):
    if operands is None:
        operands = [
            {"evidence_id": "T001.1", "value": "1200"},
            {"evidence_id": "T001.2", "value": "200"},
        ]
    return {
        "target_id": "T001",
        "action": action,
        "predicted_value": value,
        "proof": None if action == "retain_parent" else {
            "cik": QUESTION["cik"],
            "title": QUESTION["title"],
            "unit": QUESTION["unit"],
            "operation": operation,
            "operands": operands,
        },
    }


class VerifiedAmountProofTests(unittest.TestCase):
    def test_exact_public_arithmetic_is_accepted(self):
        self.assertEqual(verify_target(
            question=QUESTION, parent_value="900", opened=OPENED,
            decision=decision()), "1000")

    def test_parent_abstention_is_exact(self):
        self.assertEqual(verify_target(
            question=QUESTION, parent_value="900", opened=OPENED,
            decision=decision(action="retain_parent", value="900")), "900")

    def test_wrong_period_unit_evidence_or_arithmetic_fails(self):
        cases = []
        wrong_unit = decision(); wrong_unit["proof"]["unit"] = "USD"
        cases.append(wrong_unit)
        cases.append(decision(operands=[{"evidence_id": "missing", "value": "1000"}],
                              operation="direct"))
        cases.append(decision(value="999"))
        absent = decision(); absent["proof"]["operands"][0]["value"] = "1300"
        cases.append(absent)
        for item in cases:
            with self.subTest(item=item):
                with self.assertRaises(ValueError):
                    verify_target(question=QUESTION, parent_value="900", opened=OPENED,
                                  decision=item)

    def test_outer_boundary_falls_back_to_parent(self):
        bad = decision(value="999")
        output, audit = apply_verified_decisions(
            questions={"T001": QUESTION}, parent={"T001": "900"},
            opened={"T001": OPENED}, decisions={"T001": bad})
        self.assertEqual(output, {"T001": "900"})
        self.assertFalse(audit["T001"]["accepted"])
        self.assertTrue(audit["T001"]["reason"].startswith("PROOF_REJECTED:"))


if __name__ == "__main__":
    unittest.main()

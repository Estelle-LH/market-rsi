from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_verified_amount_company as profile


class FakeAdaptive:
    PLAN = "plan"
    PICK = "pick"

    @staticmethod
    def parsed(value):
        return value

    @staticmethod
    def question_list(packets):
        return {target: packet["standard"] for target, packet in packets.items()}

    @staticmethod
    def queries(_raw, questions):
        return {target: ["literal query"] for target in questions}

    @staticmethod
    def candidates(_index, _words, questions):
        return ({target: {"E1": {"public": True}} for target in questions},
                {target: ["literal query"] for target in questions})

    @staticmethod
    def selections(_raw, hits):
        return {target: ["E1"] for target in hits}


class FakeIndex:
    @staticmethod
    def open(_item):
        return [{"text": "For 2025 revenue was $10 and cost was $3."}]


class VerifiedAmountCompanyTests(unittest.TestCase):
    def setUp(self):
        self.old = (profile._adaptive, profile._payload, profile._companies)
        profile._adaptive = FakeAdaptive
        profile._payload = lambda prompt, data, rates: {
            "prompt": prompt, "data": data, "rates": rates}
        cik = "CIK0000000001"
        profile._companies = {cik: {
            f"T{i:03d}": {"kind": "amount"} for i in range(1, 6)}}
        self.packets = {}
        for i in range(1, 6):
            target = f"T{i:03d}"
            self.packets[target] = {
                "standard": {"cik": cik, "cutoff": "2025-01-01",
                             "target_id": target, "title": "2025 revenue", "unit": "USDm"},
                "spread": {"baseline_point": str(100 + i)},
            }

    def tearDown(self):
        profile._adaptive, profile._payload, profile._companies = self.old

    def test_missing_or_duplicate_model_rows_fail_closed(self):
        targets = ["T001", "T002"]
        parent = {"T001": "1", "T002": "2"}
        rows = {"decisions": [
            {"target_id": "T001", "action": "retain_parent",
             "predicted_value": "1", "proof": None},
            {"target_id": "T001", "action": "retain_parent",
             "predicted_value": "1", "proof": None},
        ]}
        decisions, diagnostics = profile._model_decisions(rows, targets, parent)
        self.assertEqual(diagnostics, {
            "T001": "DUPLICATE_MODEL_DECISION", "T002": "MISSING_MODEL_DECISION"})
        self.assertEqual(decisions["T002"]["predicted_value"], "2")

    def test_run_accepts_only_reproducible_public_amount(self):
        def respond(role, _payload):
            if role != "forecast":
                return {}
            rows = []
            for i in range(1, 6):
                target = f"T{i:03d}"
                if target == "T001":
                    rows.append({
                        "target_id": target, "action": "revise", "predicted_value": "7",
                        "proof": {"cik": "CIK0000000001", "title": "2025 revenue",
                                  "unit": "USDm", "operation": "difference",
                                  "operands": [{"evidence_id": "E1", "value": "10"},
                                               {"evidence_id": "E1", "value": "3"}]},
                    })
                else:
                    rows.append({"target_id": target, "action": "retain_parent",
                                 "predicted_value": str(100 + i), "proof": None})
            return {"decisions": rows}

        candidate, audit = profile.run(FakeIndex(), self.packets, {}, respond)
        values = {row["target_id"]: row["predicted_value"]
                  for row in candidate["predictions"]}
        self.assertEqual(values["T001"], "7")
        self.assertEqual(values["T002"], "102")
        self.assertEqual(audit["accepted_revision_count"], 1)
        self.assertEqual(audit["proof_verification"]["T001"]["reason"],
                         "VERIFIED_REVISION")

    def test_bad_arithmetic_preserves_exact_parent(self):
        def respond(role, _payload):
            if role != "forecast":
                return {}
            return {"decisions": [{
                "target_id": f"T{i:03d}",
                "action": "revise" if i == 1 else "retain_parent",
                "predicted_value": "8" if i == 1 else str(100 + i),
                "proof": ({"cik": "CIK0000000001", "title": "2025 revenue",
                           "unit": "USDm", "operation": "difference",
                           "operands": [{"evidence_id": "E1", "value": "10"},
                                        {"evidence_id": "E1", "value": "3"}]}
                          if i == 1 else None),
            } for i in range(1, 6)]}

        candidate, audit = profile.run(FakeIndex(), self.packets, {}, respond)
        values = {row["target_id"]: row["predicted_value"]
                  for row in candidate["predictions"]}
        self.assertEqual(values["T001"], "101")
        self.assertEqual(audit["accepted_revision_count"], 0)
        self.assertIn("arithmetic", audit["proof_verification"]["T001"]["reason"])

    def test_prompt_identity_is_stable(self):
        self.assertEqual(profile.PROFILE, "verified_amount_proof_v1")
        self.assertEqual(len(profile.PROMPT_SHA256), 64)


if __name__ == "__main__":
    unittest.main()

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_bounded_direct_company as profile


class FakeAdaptive:
    PLAN = "plan"
    PICK = "pick"

    @staticmethod
    def parsed(value): return value

    @staticmethod
    def question_list(packets):
        return {target: packet["standard"] for target, packet in packets.items()}

    @staticmethod
    def queries(_raw, questions):
        return {target: ["query"] for target in questions}

    @staticmethod
    def candidates(_index, _words, questions):
        return ({target: {"E1": {"public": True}} for target in questions},
                {target: ["query"] for target in questions})

    @staticmethod
    def selections(_raw, hits):
        return {target: ["E1"] for target in hits}


class FakeIndex:
    @staticmethod
    def open(_item):
        return [{"text": "For 2025, net revenue was $7 million."}]


class BoundedDirectCompanyTests(unittest.TestCase):
    def setUp(self):
        self.old = (profile._adaptive, profile._payload, profile._companies)
        profile._adaptive = FakeAdaptive
        profile._payload = lambda prompt, data, rates: {
            "prompt": prompt, "data": data, "rates": rates}
        cik = "CIK0000000001"
        profile._companies = {cik: {f"T{i:03d}": {"kind": "amount"}
                                    for i in range(1, 6)}}
        self.packets = {f"T{i:03d}": {
            "standard": {"cik": cik, "cutoff": "2025-01-01",
                         "target_id": f"T{i:03d}", "title": "2025 net revenue",
                         "unit": "USD millions"},
            "spread": {"baseline_point": str(100 + i)},
        } for i in range(1, 6)}

    def tearDown(self):
        profile._adaptive, profile._payload, profile._companies = self.old

    def test_model_can_select_only_a_bounded_candidate(self):
        def respond(role, _payload):
            return ({"selection": {f"T{i:03d}": "C01" if i == 1 else "parent"
                                   for i in range(1, 6)}} if role == "forecast" else {})
        candidate, audit = profile.run(FakeIndex(), self.packets, {}, respond)
        values = {row["target_id"]: row["predicted_value"]
                  for row in candidate["predictions"]}
        self.assertEqual(values["T001"], "7")
        self.assertEqual(values["T002"], "102")
        self.assertEqual(audit["accepted_revision_count"], 1)
        self.assertEqual(audit["candidate_count"], 5)

    def test_unknown_or_malformed_selection_retains_parent(self):
        def respond(role, _payload):
            return ({"selection": {f"T{i:03d}": "C99" for i in range(1, 6)}}
                    if role == "forecast" else {})
        candidate, audit = profile.run(FakeIndex(), self.packets, {}, respond)
        self.assertEqual([row["predicted_value"] for row in candidate["predictions"]],
                         ["101", "102", "103", "104", "105"])
        self.assertEqual(audit["accepted_revision_count"], 0)

    def test_prompt_identity_is_stable(self):
        self.assertEqual(profile.PROFILE, "bounded_direct_candidate_v1")
        self.assertEqual(len(profile.PROMPT_SHA256), 64)


if __name__ == "__main__":
    unittest.main()

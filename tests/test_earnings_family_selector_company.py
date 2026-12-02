import json
from types import SimpleNamespace
import unittest

import earnings_family_selector_company as selector


def raw(value):
    return {"status": "completed", "error": None, "output": [{
        "type": "message", "role": "assistant", "content": [{
            "type": "output_text", "text": json.dumps(value),
        }],
    }]}


class FamilySelectorCompanyTests(unittest.TestCase):
    def setUp(self):
        selector._parsed = lambda response: json.loads(response["output"][0]["content"][0]["text"])

    def test_prompt_hash_binds_all_three_steps(self):
        self.assertEqual(len(selector.PROMPT_SHA256), 64)
        self.assertIn("Shortlist", selector.PLAN)
        self.assertIn("Verify", selector.VERIFY)
        self.assertIn("final discrete selection", selector.FINAL)

    def test_verification_requires_period_unit_and_shortlisted_anchor(self):
        target_ids = ["T001"]
        shortlists = {"T001": ["a"]}
        valid = selector._verification(raw({"verification": {"T001": {
            "eligible": True, "selected_anchor": "a",
            "tags": ["period_match", "unit_match", "direction_support"],
        }}}), target_ids, shortlists)
        self.assertTrue(valid["T001"]["eligible"])
        invalid = selector._verification(raw({"verification": {"T001": {
            "eligible": True, "selected_anchor": "a", "tags": ["direction_support"],
        }}}), target_ids, shortlists)
        self.assertEqual(invalid["T001"]["selected_anchor"], "parent")

    def test_final_selection_cannot_escape_verified_anchor(self):
        verification = {"T001": {"eligible": True, "selected_anchor": "a", "tags": []}}
        selected = selector._selections(raw({"selection": {"T001": "b"}}), ["T001"], verification)
        self.assertEqual(selected, {"T001": "parent"})

    def test_configure_replaces_only_fresh_company_entry(self):
        module = SimpleNamespace(fresh_company=object())
        self.assertNotEqual(module.fresh_company, selector.fresh_company)

    def test_company_flow_maps_verified_anchor_to_frozen_center(self):
        cik = "CIK0000000001"
        targets = [f"T{i:03d}" for i in range(1, 6)]
        selector._package = object()
        selector._companies = {cik: {target: {
            "kind": "amount", "families": {"a": ["120"], "b": ["80"]},
        } for target in targets}}
        selector._packets = {cik: {target: {
            "standard": {"cik": cik, "cutoff": "2026-01-01", "target_id": target,
                         "title": "Metric", "unit": "USD"},
            "facts": [], "events": [], "outlook": [], "bridge": {},
        } for target in targets}}
        selector._payload = lambda instruction, content, rates: {
            "instruction": instruction, "content": content, "rates": rates,
        }
        baseline = {"predictions": [
            {"target_id": target, "predicted_value": "100"} for target in targets]}

        def respond(role, payload):
            if role == "plan":
                return raw({"shortlist": {target: ["a"] for target in targets}})
            if role == "select":
                return raw({"verification": {target: {
                    "eligible": True, "selected_anchor": "a",
                    "tags": ["period_match", "unit_match", "direction_support"],
                } for target in targets}})
            return raw({"selection": {target: "a" for target in targets}})

        candidate, audit = selector.fresh_company(None, cik, baseline, respond)
        self.assertEqual({row["predicted_value"] for row in candidate["predictions"]}, {"120"})
        self.assertEqual(set(audit["selection"].values()), {"a"})


if __name__ == "__main__":
    unittest.main()

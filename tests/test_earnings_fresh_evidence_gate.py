import unittest

from earnings_fresh_evidence_gate import build


def record(values):
    return {"predictions": [
        {"target_id": f"T{index:03d}", "predicted_value": str(value)}
        for index, value in enumerate(values, 1)
    ]}


def facts(*, filings=2, missing="1", opened=2):
    rows = []
    for index in range(opened):
        rows.append({
            "opened": True,
            "previously_uncaptured": missing,
            "row_id": f"filings/f{index % filings}.md@10#hash{index}",
            "weight": "0.5",
        })
    return {
        "candidate_rows": rows,
        "fresh_point": "2",
        "shown_point": "1",
        "original_forecast": True,
    }


class FreshEvidenceGateTests(unittest.TestCase):
    def inputs(self):
        parent = {"CIK1": record([1, 1, 1, 1, 1])}
        fresh = {"CIK1": record([2, 2, 2, 2, 2])}
        revisions = {
            "T001": facts(),
            "T002": facts(filings=1),
            "T003": facts(missing="0.5"),
            "T004": facts(opened=1),
            "T005": facts(),
        }
        audits = {"CIK1": {"revisions": revisions, "search": {}}}
        return parent, fresh, audits

    def test_only_structurally_strong_fresh_revisions_are_accepted(self):
        parent, fresh, audits = self.inputs()
        candidate, decisions = build(parent, fresh, audits)
        values = [row["predicted_value"] for row in candidate["CIK1"]["predictions"]]
        self.assertEqual(values, ["2", "1", "1", "1", "2"])
        self.assertEqual(decisions["CIK1"]["T001"]["decision"], "ACCEPT_FRESH")
        self.assertEqual(decisions["CIK1"]["T002"]["distinct_filings"], 1)
        self.assertEqual(decisions["CIK1"]["T003"]["weighted_novelty_ratio"], "0.5")

    def test_unchanged_fresh_value_is_not_counted_as_acceptance(self):
        parent, fresh, audits = self.inputs()
        fresh["CIK1"]["predictions"][0]["predicted_value"] = "1"
        candidate, decisions = build(parent, fresh, audits)
        self.assertEqual(candidate["CIK1"]["predictions"][0]["predicted_value"], "1")
        self.assertEqual(decisions["CIK1"]["T001"]["decision"], "RETAIN_PARENT")

    def test_mismatched_issuer_sets_fail_closed(self):
        parent, fresh, audits = self.inputs()
        fresh["CIK2"] = fresh["CIK1"]
        with self.assertRaisesRegex(ValueError, "Issuer sets"):
            build(parent, fresh, audits)


if __name__ == "__main__":
    unittest.main()

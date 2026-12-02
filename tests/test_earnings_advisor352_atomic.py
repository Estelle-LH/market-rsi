from decimal import Decimal as D
import unittest

from earnings_advisor352_atomic import apply_atomic, atomic_specs, family_consensus


def panel():
    parent = {}
    companies = {}
    packets = {}
    scores = {}
    for index in range(18):
        cik = f"C{index:02d}"
        parent[cik] = {"predictions": [
            {"target_id": "T001", "predicted_value": str(100 + index)},
            {"target_id": "T002", "predicted_value": "50"},
        ]}
        companies[cik] = {
            "T001": {"kind": "amount", "families": {
                "a": ["120"], "b": ["121"], "c": ["122"], "d": ["123"]}},
            "T002": {"kind": "amount", "families": {
                "a": ["50"], "b": ["50"], "c": ["50"], "d": ["50"]}},
        }
        packets[cik] = {
            target: {"standard": {"title": f"{cik} {target}"}}
            for target in ("T001", "T002")
        }
        scores[cik] = D("1") + D(index) / D(10)
    return companies, parent, scores, packets


class Advisor352AtomicTests(unittest.TestCase):
    def test_family_consensus_uses_family_centers(self):
        center, dispersion, count = family_consensus({"families": {
            "a": ["10", "12"], "b": ["20"], "c": ["30"], "d": ["40"]}})
        self.assertEqual(center, D("25"))
        self.assertEqual(dispersion, D("9.5"))
        self.assertEqual(count, 4)

    def test_specs_are_sixteen_distinct_atomic_hypotheses(self):
        companies, parent, scores, packets = panel()
        specs = atomic_specs(companies, parent, scores, packets)
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["company_id"], row["target_id"]) for row in specs}), 16)
        self.assertTrue(all(row["target_id"] == "T001" for row in specs))

    def test_apply_atomic_changes_one_value_and_preserves_parent(self):
        companies, parent, scores, packets = panel()
        spec = atomic_specs(companies, parent, scores, packets)[0]
        result = apply_atomic(parent, spec)
        self.assertNotEqual(result, parent)
        self.assertEqual(parent[spec["company_id"]]["predictions"][0]["predicted_value"], "100")
        changed = sum(
            left["predicted_value"] != right["predicted_value"]
            for cik in parent
            for left, right in zip(parent[cik]["predictions"], result[cik]["predictions"])
        )
        self.assertEqual(changed, 1)


if __name__ == "__main__":
    unittest.main()

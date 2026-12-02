import json
from pathlib import Path
import tempfile
import unittest

from earnings_advisor330_level16 import company_ids_from_plan, level16_specs, load_fresh_revisions


class Advisor330Level16Tests(unittest.TestCase):
    def test_company_order_is_exact_string_list(self):
        companies = [f"CIK{index:010d}" for index in range(25)]
        self.assertEqual(company_ids_from_plan({"companies": companies}), companies)
        with self.assertRaises(ValueError):
            company_ids_from_plan({"companies": [{"cik": cik} for cik in companies]})

    def test_sixteen_single_field_fresh_audit_specs(self):
        specs = level16_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({row["node_id"] for row in specs}), 16)
        for row in specs:
            changed = [key for key, value in row["policy"].items()
                       if value != {"gain_scale": "1", "prior_buffer": "1",
                                    "cap_multiplier": "2", "minimum_novelty_share": "0",
                                    "agreement_gate": False}[key]]
            self.assertEqual(changed, [row["changed_field"]])

    def test_load_fresh_revisions_binds_each_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for cik in ("C1", "C2"):
                path = root / "companies" / cik / "audit.json"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps({"search": {}, "revisions": {"T": {"x": cik}}}))
            revisions, bindings = load_fresh_revisions(root, ["C1", "C2"])
            self.assertEqual(list(revisions), ["C1", "C2"])
            self.assertEqual([row["cik"] for row in bindings], ["C1", "C2"])
            self.assertTrue(all(len(row["sha256"]) == 64 for row in bindings))


if __name__ == "__main__":
    unittest.main()

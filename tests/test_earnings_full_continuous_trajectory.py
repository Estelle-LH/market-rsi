import json
import tempfile
from pathlib import Path
import unittest

from earnings_full_continuous_trajectory import command_json


class FullContinuousTrajectoryTests(unittest.TestCase):
    def test_reads_final_json_receipt_line(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "stage.py"
            path.write_text("print('working')\nprint('{\"mean\": 3.4}')\n")
            self.assertEqual(command_json(["python3", str(path)], Path(raw)),
                             {"mean": 3.4})

    def test_rejects_stage_without_receipt(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "stage.py"
            path.write_text("pass\n")
            with self.assertRaises(ValueError):
                command_json(["python3", str(path)], Path(raw))


if __name__ == "__main__":
    unittest.main()

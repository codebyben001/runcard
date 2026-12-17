import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/receipt"


class HowWeShipCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.recipe_path = self.root / "recipe.json"
        self.original = json.loads((DEMO / "recipe.json").read_text())
        self.write_recipe(self.original)
        self.candidate = self.root / "receipt.json"
        self.candidate.write_bytes((DEMO / "receipt.json").read_bytes())

    def write_recipe(self, data):
        self.recipe_path.write_text(json.dumps(data), encoding="utf-8")

    def check(self, attempt):
        run = subprocess.run([sys.executable, str(ROOT / "how_we_ship.py"), "--recipe", str(self.recipe_path),
                              "--root", str(self.root), "--attempt", str(attempt)],
                             capture_output=True, check=False, text=True, timeout=5)
        self.assertEqual(run.stderr, "")
        return run.returncode, json.loads(run.stdout)

    def test_passing_report_is_deterministic(self):
        code, result = self.check(1)
        self.assertEqual((code, result["status"]), (0, "pass"))
        self.assertEqual(result["handoff"]["allowed_paths"], ["receipt.json"])
        self.assertEqual(result["decision"], {"next": "human_review", "merge_authorized": False})
        self.assertEqual((code, result), self.check(1))

    def test_regression_then_stop(self):
        self.candidate.write_bytes((DEMO / "rejected.json").read_bytes())
        code, result = self.check(1)
        self.assertEqual((code, result["status"]), (1, "fail"))
        self.assertEqual([x["id"] for x in result["cases"] if x["status"] == "fail"], ["tax-label"])
        self.assertNotIn('"Fee"', json.dumps(result))
        code, result = self.check(2)
        self.assertEqual((code, result["status"], result["decision"]["next"]), (2, "stopped", "stop"))

    def test_attempt_over_budget(self):
        self.assertEqual(self.check(3)[0], 2)

    def test_invalid_recipe_constraints(self):
        for key, value in (("path", "../receipt.json"), ("path", "other.json"),
                           ("check", "run_command"), ("id", "subtotal-label")):
            with self.subTest(key=key, val=value):
                recipe = copy.deepcopy(self.original)
                recipe["cases"][1][key] = value
                self.write_recipe(recipe)
                self.assertEqual(self.check(1)[0], 2)

    def test_allowlist_traversal(self):
        recipe = copy.deepcopy(self.original)
        recipe["allowed_paths"] = ["sub/../receipt.json"]
        self.write_recipe(recipe)
        self.assertEqual(self.check(1)[0], 2)

    def test_candidate_symlink(self):
        self.candidate.unlink()
        self.candidate.symlink_to(DEMO / "receipt.json")
        self.assertEqual(self.check(1)[0], 2)

    def test_oversized_and_duplicate_inputs_stop(self):
        for data in ('{"total":"x","total":"y"}', " " * 65537):
            with self.subTest(n=len(data)):
                self.candidate.write_text(data)
                self.assertEqual(self.check(1)[0], 2)


if __name__ == "__main__":
    unittest.main()

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STARTERS = ROOT / "cards"
DEMO = ROOT / "examples/receipt"


class WorkflowCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.card = self.workspace / "runcard.json"
        self.card.write_bytes((STARTERS / "codex.json").read_bytes())
        self.original = json.loads(self.card.read_bytes())
        self.candidate = self.workspace / "receipt.json"
        self.candidate.write_bytes((DEMO / "receipt.json").read_bytes())

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "runcard.py"), *args],
                              cwd=self.workspace, capture_output=True, check=False, text=True, timeout=5)

    def json_call(self, *args, exit_code=0):
        run = self.run_cli(*args)
        self.assertEqual(run.returncode, exit_code, run.stderr)
        return json.loads(run.stdout)

    def write(self, data):
        self.card.write_text(json.dumps(data), encoding="utf-8")

    def test_init_starters_never_clobber(self):
        before = self.card.read_bytes()
        self.assertEqual(self.run_cli("init", "--starter", "t3-review").returncode, 2)
        self.assertEqual(self.card.read_bytes(), before)
        new = self.workspace / "review.json"
        self.json_call("init", "--starter", "t3-review", "--card", str(new))
        self.assertEqual(new.read_bytes(), (STARTERS / "t3-review.json").read_bytes())
        dangling = self.workspace / "dangling"
        dangling.symlink_to(self.workspace / "missing")
        rejected = self.run_cli("init", "--card", str(dangling))
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("destination exists", rejected.stderr)
        self.assertNotIn("new starter may be incomplete", rejected.stderr)
        self.assertFalse(dangling.exists())
        self.assertTrue(dangling.is_symlink())
        missing = self.workspace / "missing-parent" / "new.json"
        rejected = self.run_cli("init", "--card", str(missing))
        self.assertEqual(rejected.returncode, 2)
        self.assertNotIn("new starter may be incomplete", rejected.stderr)
        self.assertFalse(missing.exists())

    @unittest.skipIf(sys.platform == "win32", "requires a file-size resource limit")
    def test_failed_starter_write_identifies_incomplete_new_card(self):
        import resource

        def limit_file_size():
            resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))

        new = self.workspace / "review.json"
        args = ("init", "--starter", "t3-review", "--card", str(new))
        run = subprocess.run([sys.executable, "-B", str(ROOT / "runcard.py"), *args],
                             cwd=self.workspace, capture_output=True, check=False,
                             text=True, timeout=5, preexec_fn=limit_file_size)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertIn("new starter may be incomplete", run.stderr)
        self.assertIn("--card", run.stderr)
        before = new.read_bytes()
        self.assertEqual(len(before), 1024)
        self.assertEqual(self.run_cli("validate", "--card", str(new)).returncode, 2)
        self.assertEqual(self.run_cli(*args).returncode, 2)
        self.assertEqual(new.read_bytes(), before)
        recovered = self.workspace / "recovered.json"
        self.json_call("init", "--starter", "t3-review", "--card", str(recovered))
        self.assertEqual(recovered.read_bytes(), (STARTERS / "t3-review.json").read_bytes())
        self.assertEqual(self.json_call("validate", "--card", str(recovered))["status"], "valid")
        self.assertEqual(new.read_bytes(), before)

    def test_plan_is_reproducible_without_candidate_files(self):
        self.candidate.unlink()
        self.assertEqual(self.json_call("validate")["status"], "valid")
        plan = self.json_call("plan")
        self.assertEqual(plan, self.json_call("plan"))
        self.assertEqual(plan["card_sha256"], hashlib.sha256(self.card.read_bytes()).hexdigest())
        self.assertEqual(plan["execution"], "manual")
        self.assertEqual([s["id"] for s in plan["stages"]], ["frame", "change", "check", "review"])
        self.assertTrue(all(s["harness"] == "codex" and s["max_attempts"] == 2 for s in plan["stages"]))

    def test_configurable_order_default_and_override(self):
        card = self.original
        card["harnesses"] = {"other": {"kind": "manual", "provider": "Example review model", "label": "Independent review"}}
        card["defaults"] = {"harness": "other", "max_attempts": 3}
        card["stages"][2].update({"harness": "codex", "max_attempts": 1})
        card["stages"].reverse()
        self.write(card)
        plan = self.json_call("plan")
        self.assertEqual([(s["id"], s["harness"], s["max_attempts"]) for s in plan["stages"]],
                         [("frame", "other", 3), ("change", "other", 3), ("check", "codex", 1), ("review", "other", 3)])

    def test_t3_review_handoff_is_manual(self):
        self.card.write_bytes((STARTERS / "t3-review.json").read_bytes())
        packet = self.json_call("handoff", "--stage", "review", "--format", "json")
        self.assertEqual(packet["destination"]["kind"], "t3-code")
        self.assertEqual(packet["destination"]["provider"], "Codex")
        self.assertEqual(packet["destination"]["mode"], "manual")
        self.assertEqual(packet["upstream_evidence"], ["check-report"])
        self.assertFalse(packet["evidence_attached"])
        self.assertFalse(packet["merge_authorized"])
        self.assertEqual(packet["stage"]["requested_access"], "read-only")
        self.assertIn("manual handoff", self.run_cli("handoff", "--stage", "review").stdout)
        self.assertEqual(self.run_cli("handoff", "--stage", "missing").returncode, 2)

    def test_validation_rejects_unknowns_and_cycles(self):
        invalid = [
            lambda c: c.update({"version": True}),
            lambda c: c.update({"command": "ignored"}),
            lambda c: c.update({"paths": ["../receipt.json"]}),
            lambda c: c.update({"defaults": {"harness": "unknown"}}),
            lambda c: c["stages"][0].update({"kind": "release"}),
            lambda c: c["stages"][0].update({"needs": ["review"]}),
            lambda c: c["stages"][0].update({"needs": ["unknown"]}),
            lambda c: c["stages"][2].update({"checks": ["unknown"]}),
            lambda c: c["stages"][3].update({"evidence": ["candidate-diff"]}),
            lambda c: c["checks"]["tax-label"].update({"kind": "shell"}),
            lambda c: c["checks"]["tax-label"].update({"path": "unscoped.json"}),
            lambda c: c.update({"harnesses": {"t3": {"kind": "t3-code", "provider": "Codex", "label": "Review", "token": "not-allowed"}}}),
        ]
        for n, change in enumerate(invalid):
            with self.subTest(case=n):
                card = copy.deepcopy(self.original)
                change(card)
                self.write(card)
                self.assertEqual(self.run_cli("plan").returncode, 2)
        self.card.write_text('{"version":2,"version":2}', encoding="utf-8")
        self.assertEqual(self.run_cli("validate").returncode, 2)

    def test_declared_check_paths_match_runtime_json_path_rules(self):
        for name, valid in (("d/.json", False), (".json", False),
                            ("d/receipt.json", True), ("d/.hidden.json", True),
                            ("d/..json", True)):
            with self.subTest(path=name):
                card = copy.deepcopy(self.original)
                card["paths"] = [name]
                card["checks"]["tax-label"]["path"] = name
                self.write(card)
                path = self.workspace / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((DEMO / "receipt.json").read_bytes())
                commands = (("validate",), ("plan",),
                            ("handoff", "--stage", "check", "--format", "json"))
                results = [self.run_cli(*args) for args in (*commands, ("verify", "--stage", "check"))]
                self.assertEqual([result.returncode for result in results], [0 if valid else 2] * 4)
                if valid:
                    report = json.loads(results[-1].stdout)
                    self.assertEqual(report["status"], "pass")
                    self.assertFalse(report["decision"]["merge_authorized"])
                    path.unlink()
                    self.assertEqual(self.json_call("validate")["status"], "valid")
                    self.assertEqual(self.run_cli("verify", "--stage", "check").returncode, 2)
                else:
                    self.assertTrue(all(not result.stdout for result in results))

    def test_git_internal_path_aliases_are_rejected_before_handoff_or_verify(self):
        # Case-insensitive filesystems resolve mixed-case aliases to .git.
        # Reject the reserved component portably, even on a case-sensitive host.
        git_components = [".git", ".giT", ".gIt", ".gIT", ".Git", ".GiT", ".GIt", ".GIT"]
        for component in git_components:
            with self.subTest(component=component):
                name = "fictional/" + component + "/receipt.json"
                card = copy.deepcopy(self.original)
                card["paths"] = [name]
                card["checks"]["tax-label"]["path"] = name
                card["stages"][2]["paths"] = [name]
                self.write(card)
                evidence = self.workspace / name
                evidence.parent.mkdir(parents=True, exist_ok=True)
                evidence.write_bytes((DEMO / "receipt.json").read_bytes())
                for args in (("validate",), ("plan",),
                             ("handoff", "--stage", "check", "--format", "json"),
                             ("verify", "--stage", "check")):
                    run = self.run_cli(*args)
                    self.assertEqual(run.returncode, 2, (component, args, run.stdout))
                    self.assertEqual(run.stdout, "")
                    self.assertIn("git internals are not workflow paths", run.stderr)
                    self.assertNotIn(str(self.workspace), run.stderr)
                self.assertEqual(evidence.read_bytes(), (DEMO / "receipt.json").read_bytes())

    def test_git_lookalike_path_components_remain_valid(self):
        for component in (".github", ".git-cache", "Git", "GIT-data"):
            with self.subTest(component=component):
                name = "fictional/" + component + "/receipt.json"
                card = copy.deepcopy(self.original)
                card["paths"] = [name]
                card["checks"]["tax-label"]["path"] = name
                self.write(card)
                evidence = self.workspace / name
                evidence.parent.mkdir(parents=True, exist_ok=True)
                evidence.write_bytes((DEMO / "receipt.json").read_bytes())
                self.assertEqual(self.json_call("validate")["status"], "valid")
                self.assertEqual(self.json_call("verify", "--stage", "check")["decision"],
                                 {"next": "human_review", "merge_authorized": False})

    def test_interrupted_checkpoint_identifies_invalid_evidence(self):
        self.card.write_bytes((STARTERS / "checkpoint.json").read_bytes())
        checkpoint = self.workspace / "checkpoint.json"
        args = ("verify", "--stage", "check", "--attempt", "2")
        for content in (None, b'{"generation":'):
            with self.subTest(content=content):
                if content is not None:
                    checkpoint.write_bytes(content)
                run = self.run_cli(*args)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, "")
                self.assertIn("stage 'check'", run.stderr)
                self.assertIn("check 'checkpoint-generation'", run.stderr)
                self.assertIn("'checkpoint.json'", run.stderr)
                self.assertNotIn(str(self.workspace), run.stderr)
        # A recovered checkpoint still requires an independent human review.
        checkpoint.write_text('{"generation":"fresh"}', encoding="utf-8")
        report = self.json_call(*args)
        self.assertEqual(report["decision"], {"next": "human_review", "merge_authorized": False})

    def test_verify_uses_fixed_json_check_and_stops(self):
        args = ("verify", "--stage", "check")
        self.assertEqual(self.json_call(*args)["status"], "pass")
        self.candidate.write_bytes((DEMO / "rejected.json").read_bytes())
        fail = self.json_call(*args, exit_code=1)
        self.assertEqual(fail["status"], "fail")
        self.assertEqual(fail["cases"][0]["id"], "tax-label")
        self.assertNotIn('"Fee"', json.dumps(fail))
        stopped = self.json_call(*args, "--attempt", "2", exit_code=2)
        self.assertEqual(stopped["decision"], {"next": "stop", "merge_authorized": False})
        self.assertEqual(self.run_cli("verify", "--stage", "change").returncode, 2)


if __name__ == "__main__":
    unittest.main()

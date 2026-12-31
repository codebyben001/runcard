import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/runcard/skills/review-a-patch/SKILL.md"
PLUGIN = ROOT / "plugins/runcard/plugin.json"
MARKETPLACE = ROOT / ".agents/plugins/marketplace.json"
CARD = ROOT / "cards/checkpoint.json"
FRESH = ROOT / "examples/checkpoint"
REJECTED = ROOT / "examples/checkpoint/rejected.json"


def skill_parts():
    text = SKILL.read_text(encoding="utf-8")
    prompt, marker, reference = text.partition("## Reference")
    return text, prompt, marker, reference


class LegacyHandoff(unittest.TestCase):
    def test_plugin_keeps_legacy_id_and_has_no_bootstrap(self):
        plugin = json.loads(PLUGIN.read_text(encoding="utf-8"))
        marketplace = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "runcard")
        self.assertEqual(marketplace["name"], "codebyben-runcard")
        self.assertEqual(marketplace["plugins"][0]["name"], "runcard")
        packed = json.dumps(plugin) + json.dumps(marketplace)
        for banned in ("bootstrap", "hooks", "command", "npx", "npm install"):
            self.assertNotIn(banned, packed)

    def test_skill_hands_off_without_clone_or_checker(self):
        text, prompt, marker, reference = skill_parts()
        self.assertEqual(marker, "## Reference")
        self.assertIn("disable-model-invocation: true", text)
        self.assertIn("runcard@codebyben-runcard", prompt)
        self.assertIn("https://codebyben.dev/plugin", prompt)
        self.assertIn("typed expected value", prompt)
        self.assertIn("recorded attempt", prompt)
        self.assertIn("missing attempt is unknown", prompt)
        self.assertIn("human review only", prompt)
        self.assertIn("Neither authorizes a merge", prompt)
        self.assertNotIn("git clone", prompt)
        self.assertNotIn("Clone `https://github.com/codebyben001/runcard.git`", prompt)
        self.assertNotIn("python3 runcard.py", prompt)
        self.assertNotIn("marketplace add", prompt)
        self.assertNotIn("npx ", prompt)
        self.assertNotIn("npm ", prompt)
        self.assertIn("Clone `https://github.com/codebyben001/runcard.git`", reference)
        self.assertIn("python3 runcard.py verify --card cards/checkpoint.json --stage check --root \"$tmp\" --attempt 2", reference)
        self.assertIn("python3 runcard.py verify --card cards/checkpoint.json --stage check --root examples/checkpoint", reference)

    def test_readme_points_new_tasks_to_verify(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        lead, _, rest = readme.partition("## Reproduce the example")
        self.assertIn("https://codebyben.dev/plugin", lead)
        self.assertIn("https://codebyben.dev/runcard", readme)
        self.assertIn("https://codebyben.dev/docs/runcard", readme)
        self.assertIn("https://codebyben.dev/agents/runcard", readme)
        self.assertIn("## Existing integrations", rest)
        self.assertNotIn("npx ", readme)
        self.assertNotIn("npm ", readme)
        self.assertIn("codex plugin marketplace add", rest)
        self.assertNotIn("codex plugin marketplace add", lead)

    def test_docs_distinguish_install_choice_and_evidence_handoff(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        lead, _, _ = readme.partition("## Reproduce the example")
        self.assertIn("Choose one supported method", lead)
        self.assertIn("portable", lead)
        self.assertIn("opt-in Skills CLI", lead)
        for text in (lead, skill_parts()[1]):
            self.assertIn("same revision", text)
            self.assertIn("not readiness", text)
            self.assertIn("revision and the evidence locator", text)
        self.assertIn("preserve the original trace", lead)
        self.assertIn("separately record", lead)
        for path in (ROOT / "README.md", ROOT / "AGENTS.md", SKILL):
            self.assertNotIn("only the site marketplace", path.read_text(encoding="utf-8"))


class CheckpointReference(unittest.TestCase):
    def verify(self, root, attempt=None):
        args = [sys.executable, str(ROOT / "runcard.py"), "verify", "--card", str(CARD),
                "--stage", "check", "--root", str(root)]
        if attempt is not None:
            args.extend(["--attempt", str(attempt)])
        run = subprocess.run(args, capture_output=True, check=False, text=True, timeout=5)
        self.assertEqual(run.stderr, "")
        return run.returncode, json.loads(run.stdout)

    def stale_root(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copy(REJECTED, root / "checkpoint.json")
        return root

    def test_stale_attempt_2_blocks_without_merge(self):
        code, result = self.verify(self.stale_root(), 2)
        self.assertEqual((code, result["status"]), (2, "stopped"))
        self.assertEqual(result["decision"], {"next": "stop", "merge_authorized": False})
        self.assertEqual(result["cases"][0]["field"], "generation")
        self.assertNotIn("stale", json.dumps(result["cases"]))

    def test_fresh_permits_human_review_only(self):
        code, result = self.verify(FRESH)
        self.assertEqual((code, result["status"]), (0, "pass"))
        self.assertEqual(result["decision"], {"next": "human_review", "merge_authorized": False})

    def test_omitted_attempt_is_not_a_persisted_retry_count(self):
        code, result = self.verify(self.stale_root())
        self.assertEqual(result["attempt"], 1)
        self.assertEqual((code, result["status"]), (1, "fail"))
        self.assertFalse(result["decision"]["merge_authorized"])


if __name__ == "__main__":
    unittest.main()

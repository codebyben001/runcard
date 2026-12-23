#!/bin/sh
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
isolated=$(mktemp -d)
trap 'rm -rf "$isolated"' EXIT HUP INT TERM
export CODEX_HOME="$isolated"
codex plugin marketplace add "$repo" --json > "$isolated/marketplace.json"
codex plugin add runcard@codebyben-runcard --json > "$isolated/install.json"
codex plugin list --json > "$isolated/list.json"
python3 - "$isolated" <<'PY'
import json
from pathlib import Path
import sys
home = Path(sys.argv[1])
install = json.loads((home / "install.json").read_text())
installed = Path(install["installedPath"])
assert installed.resolve().is_relative_to(home.resolve())
skill = installed / "skills/review-a-patch/SKILL.md"
assert skill.is_file()
text = skill.read_text(encoding="utf-8")
assert "disable-model-invocation: true" in text
prompt, marker, _reference = text.partition("## Reference")
assert marker == "## Reference"
assert "python3 runcard.py" not in prompt
assert "git clone" not in prompt
assert "marketplace add" not in prompt
plugin = json.loads((installed / "plugin.json").read_text())
assert plugin["name"] == "runcard"
assert "bootstrap" not in json.dumps(plugin).lower()
assert not (installed / "hooks.json").exists()
assert not any(path.suffix in {".sh", ".py", ".mjs"} for path in installed.rglob("*") if path.is_file())
entries = json.loads((home / "list.json").read_text())["installed"]
assert any(p["pluginId"] == "runcard@codebyben-runcard" and p["enabled"] for p in entries)
print("runcard installed and enabled in isolated Codex profile.")
PY
python3 - "$repo" <<'PY'
import json
import subprocess
import sys
messages = [
    {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "runcard-smoke", "version": "0.1.0"}}},
    {"method": "initialized"},
    {"id": 2, "method": "skills/list", "params": {"cwds": [sys.argv[1]], "forceReload": True}},
]
process = subprocess.Popen(["codex", "app-server", "--stdio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
try:
    process.stdin.write("".join(json.dumps(msg) + "\n" for msg in messages))
    process.stdin.flush()
    import signal
    def timeout(*_args):
        raise TimeoutError("Codex did not return skills/list")
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(15)
    try:
        response = next(line for line in map(json.loads, process.stdout) if line.get("id") == 2)
    finally:
        signal.alarm(0)
finally:
    process.terminate()
    process.wait(timeout=3)
skills = [skill for row in response["result"]["data"] for skill in row["skills"]]
assert any(s["name"] == "runcard:review-a-patch" and s["pluginId"] == "runcard@codebyben-runcard"
           and s["enabled"] for s in skills)
print("Codex exposes the runcard:review-a-patch skill.")
PY

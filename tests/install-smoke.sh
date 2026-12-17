#!/bin/sh
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
isolated=$(mktemp -d)
trap 'rm -rf "$isolated"' EXIT HUP INT TERM
export CODEX_HOME="$isolated"
codex plugin marketplace add "$repo" --json > "$isolated/marketplace.json"
codex plugin add how-we-ship@codebyben --json > "$isolated/install.json"
codex plugin list --json > "$isolated/list.json"
python3 - "$isolated" <<'PY'
import json
from pathlib import Path
import sys
home = Path(sys.argv[1])
install = json.loads((home / "install.json").read_text())
installed = Path(install["installedPath"])
assert installed.resolve().is_relative_to(home.resolve())
assert (installed / "skills/review-a-patch/SKILL.md").is_file()
entries = json.loads((home / "list.json").read_text())["installed"]
assert any(p["pluginId"] == "how-we-ship@codebyben" and p["enabled"] for p in entries)
print("How We Ship installed and enabled in isolated Codex profile.")
PY
python3 - "$repo" <<'PY'
import json
import subprocess
import sys
messages = [
    {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "how-we-ship-smoke", "version": "0.1.0"}}},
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
assert any(s["name"] == "how-we-ship:review-a-patch" and s["pluginId"] == "how-we-ship@codebyben"
           and s["enabled"] for s in skills)
print("Codex exposes the how-we-ship:review-a-patch skill.")
PY

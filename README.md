# runcard

## In the release path

On the [release path](https://codebyben.dev/path), this tool has one job: stop when the checkpoint stays stale. The stage is triage. CtxPack comes before it, in research. Baton comes after it, in the same triage stage, then Foundry in spec. The samples are scripted. No live model was scored. The combined command is `node catalog/release-path.mjs` in the codebyben.dev repository.

The CLI checks one JSON field. It does not launch an agent.

Put your Codex workflow in a versioned repo card: the spec, editable files, stages, checks and retry budget. Preview the plan locally. Hand a stage to Codex or a separate review thread with its scope and evidence requirements intact.

```text
Repo card → offline plan → manual stage handoff → local check → human review
                                                       ↘ rework or stop
```

**Example:** A rolling backfill reports success, but the checkpoint generation is still `stale`. runcard names the failing field. At the final allowed attempt, it returns **stopped** instead of asking the agent to keep trying.

## Try it without Codex

Requires Python 3.9+. After cloning, the example needs no dependencies, network, model or credentials.

```sh
git clone https://github.com/codebyben001/runcard.git
cd runcard
python3 runcard.py plan --card cards/checkpoint.json
python3 runcard.py handoff --card cards/checkpoint.json --stage review
```

The plan lists the four stages and their harness choices. The handoff describes what a reviewer should receive, not what has already run.

Stop on the parked stale checkpoint at the last allowed attempt:

```sh
tmp=$(mktemp -d)
cp examples/checkpoint/rejected.json "$tmp/checkpoint.json"
python3 runcard.py verify --card cards/checkpoint.json --stage check --root "$tmp" --attempt 2
rm "$tmp/checkpoint.json"
rmdir "$tmp"
```

That report names `checkpoint-generation` and exits **2** (`stopped → stop`). Run it interactively or handle the expected nonzero status in scripts.

The fresh fixture is the control:

```sh
python3 runcard.py verify --card cards/checkpoint.json --stage check --root examples/checkpoint
```

The verifier returns `pass → human_review` and hashes the card and checked file. A pass still goes to a person.

Attempt 1 against the same parked fixture exits **1** (`fail → rework`):

```sh
tmp=$(mktemp -d)
cp examples/checkpoint/rejected.json "$tmp/checkpoint.json"
python3 runcard.py verify --card cards/checkpoint.json --stage check --root "$tmp" --attempt 1
rm "$tmp/checkpoint.json"
rmdir "$tmp"
```

The older receipt card at `cards/codex.json` still works.

## Start a card in your repo

Choose a bounded, repeatable job. From the target repo root, substitute the full path to your runcard checkout:

```sh
python3 /path/to/runcard/runcard.py init
```

This writes only `runcard.json`, and refuses to replace it. The starter uses the receipt example: replace its spec, path and expected outcome with yours. Then run `validate` and `plan` from the target root with the same runner. Keep the card in Git so you can review changes to scope and acceptance separately from the candidate. Start with Codex only. Add another review thread only if the handoff and evidence already work.

- **[Concepts](docs/concepts.md):** what the stage, harness, evidence, gate and budget each control.
- **[Card reference](docs/workflow.md):** fields, defaults, checks, and copyable custom harness example.
- **[Manual T3 Code review](docs/workflow.md#manual-t3-code-review):** export a handoff, pick the computer and provider yourself, and preserve the same review requirements.
- **[Legacy fixture recipe](docs/recipe.md):** existing v1 `--recipe` runs still work.

## Install the Codex plugin

From the checkout root, with a Codex CLI version that supports local marketplaces:

```sh
codex plugin marketplace add "$PWD"
codex plugin add runcard@codebyben-runcard
codex
```

Invoke `$runcard:review-a-patch` and give it the card and runner. Try: “Read `cards/codex.json`, plan the workflow and check the receipt fixture without editing it. Show the evidence and next decision.” The plugin packages the workflow skill; the Python runner stays in your checkout. If the skill is missing, verify `codex plugin list` shows `runcard@codebyben-runcard` enabled, restart the session and open the repo root.

## Boundaries

The CLI never launches an agent or harness. It runs only built-in checks for top-level JSON string fields. It has no hooks, external triggers, connector calls, arbitrary shell, merges or deployments. Scope is a contract, not a sandbox. Use the harness's normal permissions, run your repo's existing tests separately under those permissions, and review the full diff. Don't put secrets or private data in a card or handoff. Retry counts are caller-supplied, not persisted. A passing check never authorizes a merge.

## Development

```sh
python3 -m unittest discover -s tests -v
sh tests/install-smoke.sh
```

See [what shipped and what didn't](docs/principles.md).

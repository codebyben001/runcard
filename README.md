# runcard

For a new task, use Verify on the [site install page](https://codebyben.dev/plugin). Ask: “What would keep this from shipping?” Pass the observed checkpoint field, the typed expected value, the stage, the recorded attempt, the revision and the evidence locator. A missing attempt is unknown. Do not assume retry counts are persisted. A checkpoint pass permits human review only, not readiness or release: Verify requires linked review, correctness and proof on the same revision.

The active product is one skill from `codebyben001/codebyben.dev`. Choose one supported method on the install page: marketplace or portable CodeByBen 2.0.0, or the opt-in Skills CLI version listed there. Start a fresh session and check that one CodeByBen skill is enabled. Save local edits before disabling an older copy. This repository stays the source for the historical checker.

For a trace scope question, use Inspect instead. Supply the allowed actions, expected effect and observed event IDs and returns. If an action diverged, preserve the original trace and separately record any later authorized trace; missing evidence stays unknown.

Skills deliver instructions and bundled static resources. They do not install a CLI, provision a Worker or run a checkout. The new skill never starts this repository, uploads the person's work here or requires this checkout.

Published samples are invented and scripted. No live model was scored. The invented migration stays BLOCK because its checkpoint is stale. A person decides production. Passing checks grant no release authority.

Keep these pages reachable:

- https://codebyben.dev/plugin
- https://codebyben.dev/runcard
- https://codebyben.dev/docs/runcard
- https://codebyben.dev/agents/runcard

## Reproduce the example

The CLI checks one JSON field. It does not launch an agent. Requires Python 3.9+. After cloning, the example needs no dependencies, network, model or credentials.

Source: https://github.com/codebyben001/runcard.git

```sh
git clone https://github.com/codebyben001/runcard.git
cd runcard
python3 runcard.py plan --card cards/checkpoint.json
python3 runcard.py handoff --card cards/checkpoint.json --stage review
```

The plan lists the four stages and their harness choices. The handoff describes what a reviewer should receive, not what has already run.

Stop on the parked stale checkpoint at the last allowed attempt, then run the fresh control. Capture the expected stop so the control still runs:

```sh
STALE=$(mktemp -d)
cp examples/checkpoint/rejected.json "$STALE/checkpoint.json"
rc=0
python3 runcard.py verify --card cards/checkpoint.json --stage check --root "$STALE" --attempt 2 || rc=$?
test "$rc" -eq 2
python3 runcard.py verify --card cards/checkpoint.json --stage check --root examples/checkpoint
```

The stale report names `checkpoint-generation` and exits **2** (`stopped → stop`). `merge_authorized` stays false. The fresh fixture returns `pass → human_review` and exits **0**. A pass still goes to a person.

Attempt 1 against the same parked fixture exits **1** (`fail → rework`):

```sh
tmp=$(mktemp -d)
cp examples/checkpoint/rejected.json "$tmp/checkpoint.json"
python3 runcard.py verify --card cards/checkpoint.json --stage check --root "$tmp" --attempt 1
rm "$tmp/checkpoint.json"
rmdir "$tmp"
```

The older receipt card at `cards/codex.json` still works.

## Existing integrations

The preserved plugin id is `runcard@codebyben-runcard`. Keep `disable-model-invocation: true`. Invoke `$runcard:review-a-patch` only on an explicit request. If CodeByBen Verify is already in the host, pass the checkpoint, typed expected value, stage and recorded attempt there. Do not start a second agent, marketplace or process. If the person only has this legacy skill, report the observed field and missing evidence inline and stop.

From an existing checkout, with a Codex CLI version that supports local marketplaces:

```sh
codex plugin marketplace add "$PWD"
codex plugin add runcard@codebyben-runcard
codex
```

The plugin packages the legacy skill. The Python runner stays in the checkout. If the skill is missing, verify `codex plugin list` shows `runcard@codebyben-runcard` enabled, restart the session and open the repo root.

On the [release path](https://codebyben.dev/path), this tool has one job: stop when the checkpoint stays stale. The stage is triage. CtxPack comes before it, in research. Baton comes after it, in the same triage stage, then Foundry in spec. The samples are scripted. No live model was scored. The combined command is `node catalog/release-path.mjs` in the codebyben.dev repository.

Put a Codex workflow in a versioned repo card: the spec, editable files, stages, checks and retry budget. Preview the plan locally. Hand a stage to Codex or a separate review thread with its scope and evidence requirements intact.

```text
Repo card → offline plan → manual stage handoff → local check → human review
                                                       ↘ rework or stop
```

**Example:** A rolling backfill reports success, but the checkpoint generation is still `stale`. runcard names the failing field. At the final allowed attempt, it returns **stopped** instead of asking the agent to keep trying.

Choose a bounded, repeatable job. From the target repo root, substitute the full path to your runcard checkout:

```sh
python3 /path/to/runcard/runcard.py init
```

This writes only `runcard.json`, and refuses to replace it. The starter uses the receipt example: replace its spec, path and expected outcome with yours. Then run `validate` and `plan` from the target root with the same runner. Keep the card in Git so you can review changes to scope and acceptance separately from the candidate. Start with Codex only. Add another review thread only if the handoff and evidence already work.

- **[Concepts](docs/concepts.md):** what the stage, harness, evidence, gate and budget each control.
- **[Card reference](docs/workflow.md):** fields, defaults, checks, and copyable custom harness example.
- **[Manual T3 Code review](docs/workflow.md#manual-t3-code-review):** export a handoff, pick the computer and provider yourself, and preserve the same review requirements.
- **[Legacy fixture recipe](docs/recipe.md):** existing v1 `--recipe` runs still work.

## Boundaries

The CLI never launches an agent or harness. It runs only built-in checks for top-level JSON string fields. It has no hooks, external triggers, connector calls, arbitrary shell, merges or deployments. Scope is a contract, not a sandbox. Use the harness's normal permissions, run your repo's existing tests separately under those permissions, and review the full diff. Don't put secrets or private data in a card or handoff. Retry counts are caller-supplied, not persisted. A passing check never authorizes a merge.

## Development

```sh
python3 -m unittest discover -s tests -v
sh tests/install-smoke.sh
```

See [what shipped and what didn't](docs/principles.md).

# RepoSteps

Give Codex a repeatable workflow for small repository changes. Put the spec, editable paths, checks and retry limit in a recipe checked into your repo. Run the recipe to get evidence for the next decision: **review**, **rework** or **stop**.

```text
Spec → scoped handoff → check → human review
                             ↘ bounded rework or stop
```

**Example:** The task is to label a receipt's tax line. The agent reports success, but the result says “Fee.” RepoSteps names the exact failing case. After the configured retry budget, it reports **stopped**, not another round of “almost done.”

## Try it without Codex

Requires Python 3.9+. Clone the repository once; the example itself needs no dependencies, network or credentials.

```sh
git clone https://github.com/codebyben001/reposteps.git
cd reposteps
```

```sh
python3 reposteps.py --recipe examples/receipt/recipe.json --root examples/receipt
```

Expect `status: pass` in the JSON, three passing case IDs and `decision.next: human_review`. The output includes hashes of the recipe and checked file, so you can identify the inputs behind the report. It never grants merge permission.

Now compare the candidate that changed `Tax` to `Fee`, without touching the passing fixture:

```sh
tmp=$(mktemp -d)
cp examples/receipt/rejected.json "$tmp/receipt.json"
python3 reposteps.py --recipe examples/receipt/recipe.json --root "$tmp" --attempt 1
python3 reposteps.py --recipe examples/receipt/recipe.json --root "$tmp" --attempt 2
rm "$tmp/receipt.json"
rmdir "$tmp"
```

The regression exits **1** on the first attempt (`fail`, case `tax-label`) and **2** on the final attempt (`stopped`). These are two explicit invocations, not a background retry system. Do not copy the commands into a script that exits on the first nonzero status without accounting for these expected results.

## Install the Codex plugin

From the checkout root, with a Codex CLI version that supports local marketplaces:

```sh
codex plugin marketplace add "$PWD"
codex plugin add reposteps@codebyben
codex
```

In Codex, invoke the `reposteps:review-a-patch` skill explicitly (type `$reposteps:review-a-patch` and select it if prompted) and ask:

> Use RepoSteps to inspect the receipt fixture. Don't edit anything. Show the acceptance cases, evidence and next decision.

The plugin packages the workflow; the deterministic runner stays in your RepoSteps checkout.

## Use it in your repo

Choose a small change with an outcome that can be checked against a JSON file, such as a label or a plain configuration value. Copy the [example recipe](examples/receipt/recipe.json) into your repository as `reposteps.recipe.json`, then replace the demo spec, editable paths and cases with your own. Keep the recipe under version control so proposed changes to it can be reviewed. Use non-sensitive inputs and keep the acceptance cases unchanged during a run.

From your target repo's root, substitute the path to your RepoSteps checkout:

```sh
python3 /path/to/reposteps/reposteps.py --recipe reposteps.recipe.json --root . --attempt 1
```

Open your target repo in Codex and invoke `$reposteps:review-a-patch`. Point it to the recipe and the runner above. RepoSteps checks top-level JSON string fields only; use your repo's existing tests for program behavior and review the full diff for unrelated edits. The [recipe and evidence reference](docs/recipe.md) describes the supported fields and exit codes.

## What it does not do

No background jobs, hooks, MCP connections, arbitrary recipe commands, model credentials, automatic delegation, merges or deployments. Python only checks toy-style JSON fields. The attempt counter is caller-supplied; the runner does not track attempts between invocations. Paths limit which inputs this verifier inspects, not what an agent could edit. The reviewer must inspect the full diff and use the platform's permissions. Do not put secret or private data in a recipe or candidate.

If the skill is missing, verify `codex plugin list` shows `reposteps@codebyben` enabled, restart the session and open the repo root. If the runner stops on an invalid input, compare it with the [recipe contract](docs/recipe.md) and try the unchanged passing fixture before debugging your candidate.

## Development

```sh
python3 -m unittest discover -s tests -v
sh tests/install-smoke.sh
```

See [what shipped and what didn't](docs/principles.md). References for documentation style: [Superpowers](https://github.com/obra/superpowers) puts workflows and onboarding up front; [gstack](https://github.com/garrytan/gstack) shows what review evidence looks like. RepoSteps is independent of both.

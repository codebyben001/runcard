# How We Ship

A shared workflow for taking Codex changes from spec to tested, reviewable code.

An agent saying “done” isn't a test result. How We Ship keeps the spec, editable paths, checks and retry budget in one recipe the repo owns. A run ends with explicit evidence and a next decision: **review**, **rework** or **stop**.

```text
Spec → scoped handoff → check → human review
                             ↘ bounded rework or stop
```

**Example:** The task is to label a receipt's tax line. The agent reports success, but the result says “Fee.” How We Ship names the exact failing case. After the configured retry budget, it reports **stopped**, not another round of “almost done.”

## Try it without Codex

Requires Python 3.9+ and a checkout of this repository. No dependencies, network or credentials.

```sh
python3 how_we_ship.py --recipe examples/receipt/recipe.json --root examples/receipt
```

Expect `status: pass` in the JSON, three passing case IDs and `decision.next: human_review`. The output includes hashes of the recipe and checked file, so you can identify the inputs behind the report. It never grants merge permission.

Now compare the candidate that changed `Tax` to `Fee`, without touching the passing fixture:

```sh
tmp=$(mktemp -d)
cp examples/receipt/rejected.json "$tmp/receipt.json"
python3 how_we_ship.py --recipe examples/receipt/recipe.json --root "$tmp" --attempt 1
python3 how_we_ship.py --recipe examples/receipt/recipe.json --root "$tmp" --attempt 2
rm "$tmp/receipt.json"
rmdir "$tmp"
```

The regression exits **1** on the first attempt (`fail`, case `tax-label`) and **2** on the final attempt (`stopped`). These are two explicit invocations, not a background retry system. Do not copy the commands into a script that exits on the first nonzero status without accounting for these expected results.

## Install the Codex plugin

From the checkout root, with a Codex CLI version that supports local marketplaces:

```sh
codex plugin marketplace add "$PWD"
codex plugin add how-we-ship@codebyben
codex
```

In Codex, invoke the `how-we-ship:review-a-patch` skill explicitly (type `$how-we-ship:review-a-patch` and select it if prompted) and ask:

> Use How We Ship to inspect the receipt fixture. Don't edit anything. Show the acceptance cases, evidence and next decision.

The plugin packages the workflow; the deterministic runner stays in this checkout. See the [recipe and evidence reference](docs/recipe.md) for what the runner validates and what the human reviewer still owns.

## What it does not do

No background jobs, hooks, MCP connections, arbitrary recipe commands, model credentials, automatic delegation, merges or deployments. Python only checks toy-style JSON fields. The attempt counter is caller-supplied; the runner does not track attempts between invocations. Paths limit which inputs this verifier inspects, not what an agent could edit. The reviewer must inspect the full diff and use the platform's permissions. Do not put secret or private data in a recipe or candidate.

If the skill is missing, verify `codex plugin list` shows `how-we-ship@codebyben` enabled, restart the session and open the repo root. If the runner stops on an invalid input, compare it with the [recipe contract](docs/recipe.md) and try the unchanged passing fixture before debugging your candidate.

## Development

```sh
python3 -m unittest discover -s tests -v
sh tests/install-smoke.sh
```

See [what shipped and what didn't](docs/principles.md). References for documentation style: [Superpowers](https://github.com/obra/superpowers) puts workflows and onboarding up front; [gstack](https://github.com/garrytan/gstack) shows what review evidence looks like. How We Ship is independent of both.

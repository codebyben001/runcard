---
name: review-a-patch
description: Use only when the person explicitly invokes this legacy runcard skill. For a new task, use CodeByBen Verify from the site install page.
disable-model-invocation: true
---

This is the legacy `runcard@codebyben-runcard` skill. Invoke it only on an explicit request. Keep `disable-model-invocation: true`.

The active product is one skill from `codebyben001/codebyben.dev`. For a new task, open Verify on the verified site install page: https://codebyben.dev/plugin. Public marketplace commands that name that remote still install the live site. New installs use CodeByBen 2.0.0. Start a fresh session and check that one CodeByBen skill is enabled. If you see an older copy, save your edits before disabling it.

New installations use only the site marketplace. Do not add this marketplace, clone this repository, or run Python verification for a new task. This skill never starts this repository, uploads the person's work here, or requires this checkout.

On an existing installation of this plugin, pass the checkpoint, the typed expected value, the stage and the recorded attempt to CodeByBen Verify. Do not start a second agent, marketplace or process.

If the person only has this legacy skill, report the observed field and missing evidence inline and stop. A missing attempt is unknown. Do not assume retry counts are persisted.

Use the rejected example at attempt 2 and a fresh example. A stale checkpoint blocks. A fresh match permits human review only. Neither authorizes a merge.

Published samples are invented and scripted. No live model was scored. The invented migration stays BLOCK because its checkpoint is stale. A person decides production. Passing checks grant no release authority.

Keep these pages reachable:

- https://codebyben.dev/plugin
- https://codebyben.dev/runcard
- https://codebyben.dev/docs/runcard
- https://codebyben.dev/agents/runcard

## Reference

Maintainers reproduce the historical checker from a trusted checkout:

Clone `https://github.com/codebyben001/runcard.git` and `cd runcard`. On the release path, the triage check stops when the checkpoint stays stale. The CLI checks one JSON field. It does not launch an agent.

Sample the stop first, from the checkout root:

```
tmp=$(mktemp -d)
cp examples/checkpoint/rejected.json "$tmp/checkpoint.json"
python3 runcard.py verify --card cards/checkpoint.json --stage check --root "$tmp" --attempt 2
```

Expect exit 2, `stopped`, and `next: stop`. Keep the fresh pass as the control:

```
python3 runcard.py verify --card cards/checkpoint.json --stage check --root examples/checkpoint
```

A pass still goes to a person. `merge_authorized` stays false.

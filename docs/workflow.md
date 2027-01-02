# Workflow card reference (v2)

Use [the Codex starter](../cards/codex.json) or [the T3 review starter](../cards/t3-review.json). Both work with the same receipt fixture.

| Key | Contract |
| --- | --- |
| `version` | Must be integer `2`. |
| `id`, `spec` | Lowercase identifier and a single-line non-sensitive outcome. |
| `paths` | Exact normalized repo-relative files the job may touch. No globs, absolute paths, traversal or Git internals. |
| `defaults.harness` | Omit for built-in `codex`, or reference a manual harness ID. |
| `defaults.max_attempts` | Omit for `2`. Supported values are 1–3. |
| `harnesses` | Manual destination metadata keyed by ID: `kind` (`t3-code` or `manual`), `label`, `provider` and optional single-line `instructions`. No paths to executables, commands, credentials or automatic launching. |
| `checks` | ID → `kind`, `path`, `field`, `expected`. v2 implements only `json_field_equals` for top-level string fields in scoped JSON files. |
| `stages` | Each has `id`, `kind`, and output `evidence` IDs. Optional: `objective`, `needs` stage IDs, narrower `paths`, `harness`, and `max_attempts`. A `verify` stage must name its `checks`. No other stage can run checks through runcard. |

Per-stage settings beat card defaults; card defaults beat the built-ins. A stage can narrow, never expand, card scope. Stage dependencies set the offline plan order. Unknown fields, check or harness references, cycles and duplicate evidence IDs fail validation; nothing is silently skipped. A plan shows requested access, derived from strategy: `implement` proposes workspace-edit and the other kinds propose read-only. Actual execution still requires the user's permission in the runtime. An independent stage does not imply concurrent execution.

Use `init --starter codex` or `init --starter t3-review` for a new card; use `--card` to point any subcommand to a differently named file. `init` refuses existing files, including symlinks. If writing a newly created starter fails, inspect the possibly incomplete file or choose a different `--card` path to retry; runcard does not remove or overwrite it. `validate` and `plan` don't need candidate files. `handoff --stage <ID>` prints Markdown to stdout; add `--format json` for the same packet as JSON. It identifies upstream evidence by name and does not attach or attest to it.

`verify --stage <ID> --root <dir> --attempt <N>` checks the chosen verification stage against that root; it doesn't call a model or read files other than the card and the JSON files used by its checks. The report excludes actual field values. Exit 0 means pass and still needs human review, exit 1 means rework, exit 2 means final-attempt stop or invalid input. If you see exit 2 on invalid input, inspect stderr and don't treat it as a valid report. If a candidate file is missing, incomplete or unreadable after interruption, the diagnostic names the verification stage, check ID and repository-relative input. Restore or finish that evidence before rerunning with the recorded attempt; the CLI does not persist attempts. Even passing verification does not determine whether unrelated paths changed; review the full diff separately.

## Change one default

Add `"defaults": {"max_attempts": 1}` to the Codex starter. Every stage without its own limit changes to one attempt. Add `"max_attempts": 2` to the check stage to make that one stage an exception. Compare the output of `plan` before and after the edit.

## Add a different manual harness

For a review environment of your choice, set the card's `harnesses` field to a map like this, then set the review stage's `"harness": "independent-review"`. Run `validate` before exporting.

```json
{
  "independent-review": {
    "kind": "manual",
    "label": "Independent review",
    "provider": "Your selected review tool",
    "instructions": "Open the candidate checkout read-only and attach the check report."
  }
}
```

There is no arbitrary script registration. To support a different test, use your existing authorized tooling and attach its evidence manually; don't put a command in the card.

## Manual T3 Code review

1. Run `python3 runcard.py handoff --card cards/t3-review.json --stage review` from the runcard checkout. The preceding stages still select Codex; only review is routed to the `t3-review` manual destination.
2. In your own T3 Code setup, select the intended workspace/computer and a Codex provider configured through [T3 Code’s Codex provider instructions](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-codex.md). Start a fresh review thread there. Authentication stays within T3 Code and its provider.
3. Paste the handoff and attach the actual scoped diff and verification report if they are suitable to share. Review-only access is a request in the handoff, not an operating-system setting. Keep normal approvals in place, don't share secrets or sensitive work, and ask for review findings without edits. A human makes the final decision.

The T3 Code destination and handoff export are tested offline. Live T3 Code launch, provider authentication and cross-harness transport are not implemented or tested here.

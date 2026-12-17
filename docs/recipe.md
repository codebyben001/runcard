# Legacy fixture recipe (v1)

For the versioned workflow card added in 0.2, see [the v2 reference](workflow.md). Existing `--recipe` commands and v1 reports are unchanged.

Start with [the receipt recipe](../examples/receipt/recipe.json). v1 deliberately supports one deterministic check, `json_field_equals`.

| Key | Meaning |
| --- | --- |
| `version` | Must be the integer `1`. |
| `id` | Lowercase identifier for the recipe. |
| `spec` | Non-sensitive, human-readable outcome statement. |
| `stages` | The ordered review vocabulary: `spec`, `handoff`, `verify`, `review`. Not executable. |
| `allowed_paths` | Exact normalized JSON paths under the chosen candidate root. No globs, absolute paths, traversal or symlinks. |
| `max_attempts` | Integer between 1 and 3. The caller advances `--attempt`; no persisted counter. |
| `cases` | Unique case ID, check identifier, allowlisted path, top-level field and expected string. Commands are rejected. |

Inputs are JSON objects limited to 64 KiB per file with duplicate keys and nonfinite numeric literals rejected. Fields are lowercase identifiers; expected values are strings. Stopped inputs return a generic invalid-input reason, intentionally without repeating file contents or paths from unvalidated input.

A passing report identifies the recipe and files checked by SHA-256, records the handoff's spec and scope, and names each outcome. It is not signed; it only describes what this invocation observed. Matching hashes let somebody reproduce the check against the same bytes. It omits expected and observed field values, but the spec, case IDs and paths are visible. Review evidence before sharing.

| Exit | Report | Next |
| --- | --- | --- |
| 0 | pass | Human review |
| 1 | fail | Rework within the budget |
| 2 | stopped | Budget exhausted or invalid input |

Review the exact diff, not just this report. Nothing checks changed paths outside the recipe, proves correctness beyond the declared cases, or approves a change for you. This workflow is designed for local, checked-out, non-sensitive fixtures.

# Principles behind runcard

| Principle | In this release | Not yet |
| --- | --- | --- |
| One team-owned workflow | Checked-in v2 card and starters; inspect changes with an offline plan. | Multi-repo catalog and migrations. |
| Automate one understood recurring job | One receipt-label regression check. | General-purpose scripting and event triggers. |
| Make handoffs legible | Stage, scope, budget, prerequisite evidence and harness metadata in Markdown or JSON. | Automatic delegation or transport. |
| Separate doing from checking | Deterministic check independent of the model's claim; selectable manual review destination. | Enforced cross-harness review. |
| Make failures reproducible | Stable case IDs plus input hashes. | Signed evidence, trace storage and replay. |
| Set a stop condition | Failed final attempt reports stopped. | Persistent budget accounting; caller owns the counter. |
| Keep consequence with a human | Evidence always ends in review, rework or stop. | Enforced branch protections are outside runcard. |
| Keep permissions narrow | One built-in JSON check, no arbitrary command execution, no background or release abilities. | No claim of sandboxing or isolation from an agent's own permissions. |

These are design choices, not claims about production usage. The next extension should serve a demonstrated recurring maintenance task and include a passing case, a failing case and a stop condition before adding more workflow surface.

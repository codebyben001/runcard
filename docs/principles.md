# Principles behind the first slice

| Principle | In this release | Not yet |
| --- | --- | --- |
| One team-owned workflow | Checked-in recipe with a version and explicit stages. | Multi-repo catalog and migrations. |
| Automate one understood recurring job | One receipt-label regression check. | General-purpose scripting and event triggers. |
| Make handoffs legible | Spec, allowed paths and case IDs in the report. | Parallel routing; no automatic agent delegation. |
| Separate doing from checking | Deterministic check independent of the model's claim. | Independent cross-harness review. |
| Make failures reproducible | Stable case IDs plus recipe and candidate hashes. | Signed evidence, trace storage and replay. |
| Set a stop condition | Failed final attempt reports stopped. | Persistent budget accounting; caller owns the counter. |
| Keep consequence with a human | Evidence always ends in review, rework or stop. | Enforced branch protections are outside How We Ship. |
| Keep permissions narrow | One built-in JSON check, no arbitrary command execution, no background or release abilities. | No claim of sandboxing or isolation from an agent's own permissions. |

These are design choices, not claims about production usage. The next extension should serve a demonstrated recurring maintenance task and include a passing case, a failing case and a stop condition before adding more workflow surface.

# A software factory you can review in Git

Infrastructure as code makes configuration visible before a change applies. Factory as code does the analogous job for your engineering workflow: a diff can show that a stage moved, a check changed, or a reviewer got a different destination. **runcard plans; it does not apply.** The repo owns the card. The human and the selected harness own execution and permissions.

| Concept | Meaning in runcard |
| --- | --- |
| Card | Versioned JSON defining the job, scope, stages, checks and defaults. |
| Stage | A named unit of work: plan, implement, verify or review. Each declares what it needs and the evidence it should produce. |
| Harness | The tools and environment where the work happens. `codex` is the built-in default. T3 Code and another harness can be described as manual destinations. |
| Handoff | A portable packet with the resolved stage, objective, scope, harness, check specs and the names of required upstream evidence. Attach the actual reviewed evidence yourself. |
| Evidence | An artifact somebody else can inspect: a diff, a report or a review note. Verification records case IDs and hashes of the checked inputs; it is not signed proof of correctness. |
| Gate | A human reads the evidence, checks the diff and decides whether to approve, request rework or stop. Verification never authorizes a merge. |
| Budget | Per-stage maximum attempts from the card. The caller advances the attempt number; runcard does not store a counter or automatically retry. |

Start with one frequent job and Codex throughout. Make the passing case, failing case and stop condition explicit. Once that path works, try a separate review thread if it gives you a different perspective. **T3 Code using the Codex provider is another session or environment, not automatically a different underlying model.**

Planning is offline and leaves the working tree unchanged. The plan resolves dependencies and defaults; it does not start jobs, reserve workspaces or declare upstream stages complete. The scope and requested access in a handoff do not grant any capability.

## Prior art

[Warp’s Open Factory Spec](https://www.warp.dev/open-source/open-factory-spec) documents a declarative, version-controlled factory description independent of infrastructure. runcard borrows that architectural distinction, not the format: it is not an OFS implementation and does not import Warp factories. [OpenAI’s plugin packaging guide](https://developers.openai.com/plugins/build/plugins) documents the portable manifest and repo marketplace used here.

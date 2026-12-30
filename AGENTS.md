# runcard contributor map

- `runcard.py` is the existing v1 JSON fixture verifier and entry point. Keep v1 flags, report schema and exit codes compatible.
- `runcard_workflow.py` validates and plans v2 cards, exports handoffs, and runs its fixed JSON verifier. It must not launch harnesses, execute repo-supplied commands, make network calls or authorize release actions.
- `cards/codex.json` and `cards/t3-review.json` are starter cards. Test their exact documented invocations. `examples/receipt/` is intentionally synthetic. Retain `cards/checkpoint.json` as reference behavior for the stale-checkpoint stop.
- `plugins/runcard/skills/review-a-patch/SKILL.md` is the manually invoked legacy handoff. Preserve `runcard@codebyben-runcard` and `disable-model-invocation: true`. The plugin does not package, clone or execute the local runner. New installations use only the site marketplace. Marketplace and portable installs use CodeByBen 2.0.0.
- Read [concepts](docs/concepts.md) and [the v2 contract](docs/workflow.md) before changing fields or defaults. No credentials in configs or fixtures; profiles remain under the user's control.
- Verify with `python3 -m unittest discover -s tests -v` and `sh tests/install-smoke.sh`. The smoke test installs into an isolated Codex profile and checks skill discovery.

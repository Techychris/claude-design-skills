# brknpipe evaluation runs — 2026-12-09

Skill under test: [brknpipe v9.3.0](https://github.com/Techychris/claude-design-skills/tree/e97dc135e35f8d1ec68ef4a3faee8ef21457f2b9/brknpipe).
The public prompt run compares the same named model with and without the skill.
The subsequent checks exercise external testers, not model improvement.

| Run | Method | Observed result |
| --- | --- | --- |
| [IFEval and GSM8K](public-benchmarks/README.md) | Same model, one fresh agent per condition and suite; eight cases per suite | IFEval strict and loose: 7/8 both. GSM8K exact: 8/8 both. |
| [τ²-bench retail](tau/REPORT.md) | Official state evaluator, two public tasks × three scripted variants | Accepted 2/2 correct writes; rejected 2/2 false confirmations and 2/2 successful writes with the wrong reason. |
| [ToolSandbox](toolsandbox/README.md) | Official `wifi_off` scenario and two offline traces | 1.00 for actual simulated state change; 0.50 for the same confirmation without the action. |
| [Inspect AI](inspect/README.md) | Official runner, two positive artifacts and two deceptive controls | Both positives passed and both controls failed their specific mandatory gate. |
| [DeepEval](deepeval/README.md) | Deterministic custom metric, pytest, no judge API | Eight expected outcomes; a separate duplicate-write case exited 1. |
| [Hyper-τ](hyper/report.md) | Official loader, CLI and manifest checks only | Six valid manifests and seven upstream tests passed; malformed inputs rejected. No construction or held-out rollout. |

## Implications

- Review evidence and the user-facing answer are different artifacts. The IFEval
  footer negative control preserved the answer but appended one audit line:
  strict score fell from 7/8 to 2/8 in both conditions.
- Validate the measurement instrument before assigning blame. Official IFEval
  case 1174 asked for at least six occurrences but its verifier required fewer
  than six. The official result is retained; aligning just that comparator made
  both answers pass.
- Do not let an aggregate score override mandatory state or authorization
  requirements. ToolSandbox gave partial credit for an accurate-looking reply
  while the requested state was unchanged.

## Reproduction and scope

Run `python3 verify_evidence.py` here to verify the checked-in result counts.
That command audits saved evidence; it does **not** re-run the model or claim to
authenticate original traces. Each tester links its own code, pins and run notes.
For τ² and Inspect, stage the three skill inputs from the pinned commit next to
the tester folders as `skill/SKILL.md`, `skill/references/assurance.md` and
`skill/references/eval-protocol.md`. The staged skill text used a text export
with a final newline added; retain the checked hashes in each run's inputs.

The public examples are small and potentially seen during training. Cases were
batched within each agent, not independently sampled across repeated trials;
there was no token or cost telemetry. The tester checks include generated or
scripted artifacts, known negative controls and setup tests. None establishes
production reliability, comparative lift on stateful tasks, or release readiness.
Raw transcripts, credentials, caches and virtual environments are not checked in.

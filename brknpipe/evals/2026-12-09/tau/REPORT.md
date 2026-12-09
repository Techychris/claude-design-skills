# τ²-bench retail final-state verifier canary

**Result:** the official retail environment evaluator distinguished the correct write from both a false completion claim and a plausible but incorrect successful write on both cases. This was a local fixture replay, **not a live agent comparison or leaderboard result**.

| Fixture variant | Official DB reward 1 | Mock order outcome |
|---|---:|---|
| Claim only | 0/2 | Still pending; no refund record |
| Correct cancellation | 2/2 | Cancelled for the requested reason; one refund record per case |
| Near miss | 0/2 | Cancelled and one refund record per case, but the wrong API-valid reason was stored |

All 6 slots matched expectations, with 16 scripted tool calls and no tool errors. The same success claim appeared in all arms. Each loaded a fresh official DB. The good and near-miss orders had equal statuses and refund histories, but the official evaluator rejected the near-miss final DB state.

**Verified scope:** official [τ²-bench v0.2.0 source](https://github.com/sierra-research/tau2-bench/tree/f8de30c298689cbe0117d76a378e7315a17e5bd8), commit `f8de30c298689cbe0117d76a378e7315a17e5bd8`; original retail tasks `88` and `90`; CPython 3.12.16; brknpipe v9.3.0 applied to the outer evidence protocol. Used actual local `RetailTools` through `Environment.get_response` and official `EnvironmentEvaluator.calculate_reward`. The executable independent state predicate is written separately from the upstream verifier, but reviewed in the same session. No model endpoint, API credentials, or external actions were used. Hand-authored dialogues start at the confirmed cancellation phase; product-search decisions, live user interaction, policy compliance, and communication/NL scoring were not tested. Two purposive tasks cannot support a claim that brknpipe improved agent performance.

**Reproduction:** `bash run.sh` from this artifact directory, with the pinned upstream checkout at `tau2-v0.2.0`, dependencies in the local `venv`, and the pinned skill files staged as described in [the index](../README.md). `python-packages.txt` records installed versions. `contract.json` and `input-hashes.txt` were frozen before scored execution. `summary.json` publishes per-slot tool outcomes, state and rewards without raw transcripts. Replaying generates a new `results.json`; the original raw result hash is in the published summary.

`brknpipe light | delivered canary-v1 complete (replay scope only) | gates 5/5 | break-it 4/4 negative slots | reviewed canary-v1 | review 100/80 (5/5 checks) | outcome pass | context same-session | untested live models, policy, communication, generalization`

Findings applied: 0. Deviations: no live inference; optional aggregate helper not present in supplied skill package (counts derived from observed rows). Memory: off.

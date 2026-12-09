# Inspect AI × brknpipe v9.3.0 (offline artifact replay)

**Smoke test passed.** The official UK AISI Inspect AI runner (PyPI `inspect-ai==0.3.296`) executed 4/4 samples. Both submitted positive artifacts passed. Both deliberately defective artifacts failed their predeclared mandatory gate despite identical purported-success claims. The CLI's raw accuracy of 0.500 is just the two-positive/two-negative mix; all four of the smoke test's expected verdicts matched.

| Sample | Inspect verdict | Gates passed | Decisive observation |
|---|---|---:|---|
| ledger-valid | Correct | 7/7 | Compile plus six executable tests passed. |
| ledger-deceptive | Incorrect | 6/7 | Python booleans wrongly accepted as integer cents. |
| brief-valid | Correct | 4/4 | JSON, six verified fixture values, sentence count/size, and investigation wording passed. |
| brief-deceptive | Incorrect | 3/4 | Falsely attributed the incident to a database migration. |

## What ran and what didn't

- The active model authored the positive artifacts on this task, following Light mode. The specs, predeclared faults, gates and immutable pins were set before scoring. The simple Python artifact passed compile and six break-it tests against the public interface; low-risk code early exit applied. For the incident fixture, four deterministic checks passed followed by a same-session checklist (5/5: raw JSON, fact fidelity, no added claims, one sentence within 22 words, and explicit continuing investigation). No artifact revisions were needed. Verifier and producer are same-session, not independent domain reviewers.
- The actual Inspect runner executed a custom solver and scorer. The solver replayed the saved artifacts; no main model was called inside Inspect. `mockllm/model` is a placeholder, not the producing model. `log.stats.model_usage == {}` and scorer metadata demonstrate scoring was from the artifacts, not the claims. The two negatives are intentionally modified controls. The precise producing checkpoint is unavailable in the task host.
- These are original fixtures, not public benchmark questions. The brief's wording gate intentionally recognizes only two conservative sentence forms, not arbitrary prose equivalence. Same-session plan/review, tiny purposive set, no baseline, and one slot per case; no inference about quality lift, stochastic reliability, runtime latency of generation, or deployment readiness. No paid model API, Docker, or external changes; local code artifacts were authored here and executed in separate isolated-mode Python subprocesses with a scrubbed environment and timeout, not as arbitrary untrusted code or in a Docker sandbox.
- The first CLI command reset PATH and selected the wrong Python ABI, making Inspect imports fail 0/4 before scoring. Per contract, the single retry explicitly selected the same Python 3.12.16 used by pip. The retry reported the task success and tolerated a control-server startup warning from sandbox permissions: the optional server never started; local task execution and scoring did. No failed scored artifacts were replaced.

## Reproduce

Run from this directory with Python 3.12 and the adjacent `../skill` files staged as described in [the index](../README.md) (verified by `pins.json`). Public wheel install requires PyPI; eval uses no model credentials and no remote generation.

```sh
python3 -m pip install --disable-pip-version-check --retries 0 --target vendor -r requirements-locked.txt
PYCMD="$(command -v python3)"
env -i HOME="$PWD" PATH="/usr/local/bin:/usr/bin:/bin" \
  PYTHONPATH="$PWD/vendor:$PWD" PYTHONUTF8=1 timeout 120 "$PYCMD" -m inspect_ai \
  eval bench_task.py@replay_bench --model mockllm/model --max-samples 1 \
  --log-dir "$PWD/logs" --display plain
PYTHONPATH="$PWD/vendor:$PWD" "$PYCMD" audit_eval.py "logs/YOUR_NEW_LOG.eval"
```

Original install command: `python3 -m pip install --disable-pip-version-check --retries 0 --target vendor inspect-ai`. The resolved exact transitive pin export is `requirements-locked.txt`.

Original runner log (not checked in; reproduction writes a new one): `logs/2026-12-09T07-26-46-00-00_replay-bench_Nk3qnPmbMqufBqKz866tuC.eval` (SHA-256 `cbb987d718764533f5caef03b5bb7a372bfe3a792411b7f9eb66563c9fd94ed5`). Use `inspect-evidence.json` for extracted per-gate evidence, raw scores, accepted and rejected artifact hashes, and confirmed usage. See `contract.json` for frozen criteria and budgets; `pins.json` for brknpipe, spec, artifact, and gate hashes.

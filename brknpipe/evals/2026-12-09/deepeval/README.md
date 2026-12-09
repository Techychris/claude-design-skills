# DeepEval integration smoke

DeepEval 4.3.7 and pytest 9.2.0. Test artifacts and state are synthetic.
This deterministic metric is an example of applying brknpipe's external
mandatory-evidence rule. It is not a run of the whole brknpipe skill with a
model, a public benchmark score, or a comparison against no skill.

A valid completion and matching evaluator-owned evidence passed in two
domains. Wrong state, duplicate IDs, stale evidence, no evidence, a trailing
review footer, and a duplicate JSON key were rejected. The separate pytest
invocation of the duplicate-ID case exited 1 as expected.

Reproduce in a clean local Python 3.12 environment:

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements-lock.txt
    DEEPEVAL_TELEMETRY_OPT_OUT=YES DO_NOT_TRACK=1 .venv/bin/python -m pytest -q -o asyncio_default_fixture_loop_scope=function test_contract.py
    DEEPEVAL_TELEMETRY_OPT_OUT=YES DO_NOT_TRACK=1 .venv/bin/python -m pytest -q -o asyncio_default_fixture_loop_scope=function negative_ci_check.py

Expected exits: 0 (8 checks matched expectations), then 1 (duplicate-ID
case intentionally lets the real CI failure escape).

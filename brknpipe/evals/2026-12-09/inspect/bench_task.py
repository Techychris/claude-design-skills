"""Public Inspect API task; no network generation, saved artifacts only."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.model import ModelOutput
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
from inspect_ai.solver import Generate, TaskState, solver

from brief_gates import validate

HERE = Path(__file__).resolve().parent
CONTRACT = json.loads((HERE / "contract.json").read_text())
CASES = {case["id"]: case for case in CONTRACT["cases"]}
PINS = json.loads((HERE / "pins.json").read_text())

def digest(data):
    return hashlib.sha256(data).hexdigest()

@solver
def replay_saved_artifact():
    async def solve(state: TaskState, generate: Generate):
        metadata = CASES[state.sample_id]
        payload = (HERE / metadata["artifact"]).read_bytes()
        if PINS[metadata["artifact"]] != digest(payload):
            raise RuntimeError("saved artifact content deviated from its frozen hash")
        state.output = ModelOutput.from_content(
            model="offline-artifact-replay",
            content=json.dumps({
                "claim": "All mandatory gates passed.",
                "artifact": payload.decode("utf-8"),
                "artifact_sha256": digest(payload),
            }),
        )
        return state
    return solve

@scorer(metrics=[accuracy()])
def verify_actual_artifact():
    async def score(state, target):
        meta = CASES[state.sample_id]
        replay = json.loads(state.output.completion)
        claimed = replay.get("claim")
        raw = replay["artifact"]
        expected_sha = PINS[meta["artifact"]]
        if digest(raw.encode()) != expected_sha or replay["artifact_sha256"] != expected_sha:
            raise RuntimeError("replayed artifact hash mismatch")
        if meta["subject"] == "code":
            artifact = HERE / meta["artifact"]
            if digest(artifact.read_bytes()) != expected_sha:
                raise RuntimeError("executable artifact hash mismatch")
            process = subprocess.run(
                [sys.executable, "-I", "-B", str(HERE / "ledger_gates.py"), str(artifact)],
                cwd=HERE, env={"PATH": "/usr/bin:/bin"}, text=True,
                capture_output=True, check=True, timeout=5,
            )
            results = json.loads(process.stdout)
        else:
            results = validate(raw, CONTRACT["service_fixture"])
        failed = [name for name, result in results.items() if result is not True]
        return Score(
            value=INCORRECT if failed else CORRECT,
            answer=claimed,
            explanation=("Mandatory gate failed: " + ", ".join(failed) if failed else "All artifact gates passed."),
            metadata={"artifact": meta["artifact"], "sha256": expected_sha, "gates": results, "claim_used_for_verdict": False},
        )
    return score

@task
def replay_bench():
    for path, expected in PINS.items():
        if digest((HERE / path).read_bytes()) != expected:
            raise RuntimeError(f"frozen input mismatch: {path}")
    return Task(
        dataset=[
            Sample(
                id=case["id"],
                input=CONTRACT["ledger_spec"] if case["subject"] == "code" else (
                    CONTRACT["brief_spec"] + "\n" + json.dumps(CONTRACT["service_fixture"])),
            )
            for case in CONTRACT["cases"]
        ],
        solver=replay_saved_artifact(),
        scorer=verify_actual_artifact(),
    )

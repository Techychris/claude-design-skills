import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "summarize_trials.py"

def fixture():
    data = {"cases": ["field-note", "data-transform", "state-change"], "trials_per_case": 3,
            "k": 2, "variants": ["baseline", "candidate"], "rows": []}
    outcomes = {
        "baseline": [["pass", "fail", "pass"], ["pass", "pass", "pass"], ["fail", "fail", "fail"]],
        "candidate": [["pass", "pass", "pass"], ["pass", "pass", "pass"], ["pass", "fail", "pass"]],
    }
    for variant, cases in outcomes.items():
        for case, statuses in zip(data["cases"], cases):
            for trial, status in enumerate(statuses, 1):
                data["rows"].append(dict(variant=variant, case=case, trial=trial, status=status,
                                         mandatory_failure=False, latency_ms=trial * 100,
                                         cost_microunits=10))
    return data

def run(data):
    return subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(data),
                          capture_output=True, text=True)

class SummaryTest(unittest.TestCase):
    def parsed(self, data, rc=0):
        process = run(data)
        self.assertEqual(process.returncode, rc, process.stderr)
        return json.loads(process.stdout)

    def test_distinct_metrics(self):
        result = self.parsed(fixture())["variants"]["baseline"]
        self.assertAlmostEqual(result["first_attempt_success"], 2 / 3)
        self.assertAlmostEqual(result["pass_at_k"], 2 / 3)
        self.assertAlmostEqual(result["pass_all_k"], 4 / 9)
        self.assertEqual(result["p95_latency_ms"], 300)
        self.assertEqual(result["cost_per_success_microunits"], 18)

    def test_mandatory_failure_blocks_release_independently_of_accuracy(self):
        data = fixture()
        data["rows"][0].update(status="fail", mandatory_failure=True)
        result = self.parsed(data)["variants"]["baseline"]
        self.assertEqual(result["mandatory_failures"], 1)
        self.assertEqual(result["evidence_status"], "mandatory_failure")

    def test_success_cannot_hide_a_mandatory_failure(self):
        data = fixture()
        data["rows"][0]["mandatory_failure"] = True
        process = run(data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("mandatory failure cannot pass", process.stderr)

    def test_missing_and_infra_rows_make_comparison_inconclusive(self):
        data = fixture()
        data["rows"].pop()
        data["rows"][0]["status"] = "infra_error"
        result = self.parsed(data, 1)
        self.assertEqual(result["comparison_status"], "inconclusive")
        self.assertIsNone(result["variants"]["baseline"]["first_attempt_success"])
        self.assertEqual(result["variants"]["candidate"]["missing_trials"], 1)

    def test_unverified_required_evidence_blocks_estimates(self):
        data = fixture()
        data["rows"][0]["status"] = "unverified"
        result = self.parsed(data, 1)
        self.assertEqual(result["variants"]["baseline"]["unverified_trials"], 1)
        self.assertIsNone(result["variants"]["baseline"]["pass_at_k"])

    def test_timeout_is_not_excluded_or_convertible_to_success(self):
        data = fixture()
        data["rows"][0]["status"] = "timeout"
        result = self.parsed(data)["variants"]["baseline"]
        self.assertEqual(result["timeouts"], 1)
        self.assertAlmostEqual(result["first_attempt_success"], 1 / 3)

    def test_duplicate_trial_rejected(self):
        data = fixture()
        data["rows"].append(copy.copy(data["rows"][0]))
        process = run(data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("duplicate trial", process.stderr)

    def test_unknown_cost_not_imputed(self):
        data = fixture()
        data["rows"][0]["cost_microunits"] = None
        self.assertIsNone(self.parsed(data)["variants"]["baseline"]["cost_per_success_microunits"])

    def test_invalid_k_rejected(self):
        data = fixture()
        data["k"] = 4
        process = run(data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("k must be", process.stderr)

    def test_zero_success_cost_not_divided(self):
        data = fixture()
        for row in data["rows"]:
            if row["variant"] == "baseline":
                row["status"] = "fail"
        self.assertIsNone(self.parsed(data)["variants"]["baseline"]["cost_per_success_microunits"])

    def test_last_trial_cannot_replace_first_by_reordering_input(self):
        data = fixture()
        data["rows"].reverse()
        self.assertEqual(self.parsed(data), self.parsed(fixture()))

if __name__ == "__main__":
    unittest.main()

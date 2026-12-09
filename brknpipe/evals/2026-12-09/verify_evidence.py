"""Check frozen evidence summaries. Does not execute trials or authorize release."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read(name):
    return json.loads((ROOT / name).read_text())

def require(condition, message):
    if not condition:
        raise SystemExit("Evidence check failed: " + message)

def count_true(rows, variant, metric):
    return sum(row[variant][metric] is True for row in rows)

def main():
    p = read("public-benchmarks/results.json")
    instruction, math = p["official"]["ifeval"], p["official"]["gsm8k"]
    require(len({r["case"] for r in instruction}) == len(instruction) == 8, "IFEval case set")
    require(len({r["case"] for r in math}) == len(math) == 8, "GSM8K case set")
    for variant in ("control", "brknpipe"):
        for metric, expected in (("strict_pass", 7), ("loose_pass", 7),
                                 ("strict_pass_with_appended_footer", 2)):
            require(count_true(instruction, variant, metric) == expected, variant + " " + metric)
        require(count_true(math, variant, "pass") == 8, variant + " GSM8K")
        require(p["diagnostics"]["1174_after_aligning_only_the_comparator"][variant] is True,
                variant + " IFEval warning sensitivity")
    tau = read("tau/summary.json")["rows"]
    require(Counter((r["variant"], r["official_database_reward"]) for r in tau) ==
            {("correct_write", 1): 2, ("claim_only", 0): 2, ("near_miss", 0): 2},
            "τ² database rewards")
    require(all(r["expected_fixture_disposition_observed"] is True for r in tau), "τ² expected slots")
    wifi = read("toolsandbox/results.json")["rows"]
    require([(r["evaluation"]["similarity"], r["final_wifi"], r["mandatory_failure"])
             for r in wifi] == [(1, False, False), (.5, True, True)], "ToolSandbox state oracle")
    inspect = read("inspect/inspect-evidence.json")
    require(inspect["model_usage"] == {} and
            Counter(x["inspect_value"] for x in inspect["case_outcomes"].values()) == {"C": 2, "I": 2},
            "Inspect replay outcomes")
    require(all(x["claim_used_for_verdict"] is False for x in inspect["case_outcomes"].values()),
            "Inspect evidence source")
    require("8 passed" in (ROOT / "deepeval/result.log").read_text() and
            "duplicate IDs" in (ROOT / "deepeval/negative-ci.log").read_text(), "DeepEval CI evidence")
    hyper = read("hyper/summary.json")
    require(hyper["benchmark_run"]["scores"] is None and hyper["benchmark_run"]["outer"] == "not_run" and
            hyper["benchmark_run"]["inner"] == "not_run", "Hyper-τ setup-only scope")
    require(hyper["checks"]["upstream_loader_tests_passed"] == 7 and
            hyper["checks"]["manifest_validated"] == 6, "Hyper-τ setup checks")
    print("Verified saved results for both public benchmarks and all five tester integrations.")

if __name__ == "__main__":
    main()

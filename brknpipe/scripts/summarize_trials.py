"""Summarize a balanced, predeclared eval matrix. Never authorizes release."""
import json
import math
import sys
from collections import Counter
from statistics import mean

STATUSES = {"pass", "fail", "timeout", "infra_error", "unverified"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def valid_names(value):
    return (isinstance(value, list) and bool(value)
            and all(isinstance(x, str) and x.strip() and x == x.strip() for x in value)
            and len(set(value)) == len(value))

def summarize(data):
    require(isinstance(data, dict), "expected a JSON object")
    cases, variants = data.get("cases"), data.get("variants")
    n, k = data.get("trials_per_case"), data.get("k")
    require(valid_names(cases) and valid_names(variants), "cases and variants must be unique nonempty string lists")
    require(len(variants) >= 2, "at least two variants are required")
    require(type(n) is int and n >= 1, "trials_per_case must be a positive integer")
    require(type(k) is int and 1 <= k <= n, "k must be an integer between 1 and trials_per_case")
    require(isinstance(data.get("rows"), list), "rows must be a list")
    case_set, variant_set = set(cases), set(variants)
    indexed = {v: {} for v in variants}
    for row in data["rows"]:
        require(isinstance(row, dict), "each row must be an object")
        v, c, trial = row.get("variant"), row.get("case"), row.get("trial")
        status, mandatory = row.get("status"), row.get("mandatory_failure")
        require(isinstance(v, str) and isinstance(c, str) and v in variant_set and c in case_set,
                "row references an undeclared variant or case")
        require(type(trial) is int and 1 <= trial <= n, "trial number outside the declared range")
        require((c, trial) not in indexed[v], "duplicate trial")
        require(isinstance(status, str) and status in STATUSES, "unknown trial status")
        require(type(mandatory) is bool, "mandatory_failure must be explicitly true or false")
        require(not (status == "pass" and mandatory), "a mandatory failure cannot pass")
        for field in ("latency_ms", "cost_microunits"):
            value = row.get(field)
            require(value is None or (type(value) is int and value >= 0),
                    field + " must be a nonnegative integer or null")
        indexed[v][c, trial] = row

    results = {}
    expected = len(cases) * n
    for v, slots in indexed.items():
        rows = list(slots.values())
        counts = Counter(row["status"] for row in rows)
        mandatory = sum(row["mandatory_failure"] for row in rows)
        missing = expected - len(rows)
        complete = missing == 0 and counts["infra_error"] == 0 and counts["unverified"] == 0
        result = dict(planned_trials=expected, recorded_trials=len(rows), missing_trials=missing,
                      passes=counts["pass"], failures=counts["fail"], timeouts=counts["timeout"],
                      infra_errors=counts["infra_error"], unverified_trials=counts["unverified"],
                      mandatory_failures=mandatory,
                      matrix_complete=complete,
                      evidence_status="mandatory_failure" if mandatory else
                      ("measured" if complete else "inconclusive"),
                      first_attempt_success=None, pass_at_k=None, pass_all_k=None,
                      p95_latency_ms=None, cost_per_success_microunits=None)
        if complete:
            by_case = [sum(slots[c, i]["status"] == "pass" for i in range(1, n + 1)) for c in cases]
            denominator = math.comb(n, k)
            result["first_attempt_success"] = mean(slots[c, 1]["status"] == "pass" for c in cases)
            result["pass_at_k"] = mean(1 - math.comb(n - successes, k) / denominator for successes in by_case)
            result["pass_all_k"] = mean(math.comb(successes, k) / denominator for successes in by_case)
            latencies = [row.get("latency_ms") for row in rows]
            if all(x is not None for x in latencies):
                result["p95_latency_ms"] = sorted(latencies)[(95 * len(latencies) + 99) // 100 - 1]
            costs = [row.get("cost_microunits") for row in rows]
            if counts["pass"] and all(x is not None for x in costs):
                result["cost_per_success_microunits"] = sum(costs) / counts["pass"]
        results[v] = result
    status = "inconclusive" if any(not item["matrix_complete"] for item in results.values()) else "measured"
    return {"comparison_status": status, "cases": len(cases), "trials_per_case": n,
            "k": k, "variants": results}

def main():
    try:
        result = summarize(json.load(sys.stdin))
    except (ValueError, OverflowError) as error:
        print("Invalid eval input: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 1 if result["comparison_status"] == "inconclusive" else 0

if __name__ == "__main__":
    sys.exit(main())

"""Verifier written from the frozen interface spec before the artifacts."""
import copy
import json
import runpy
import sys
from pathlib import Path

def debit(amount, currency="USD"):
    return {"kind": "debit", "currency": currency, "amount_cents": amount}

def rejects(fn, test_rows):
    try:
        fn(test_rows)
    except ValueError:
        return True
    return False

def generator_unchanged(fn):
    record = [debit(6), debit(4, "EUR")]
    before = copy.deepcopy(record)
    return fn(iter(record)) == {"USD": 6, "EUR": 4} and record == before

def main(path):
    compile(path.read_bytes(), str(path), "exec")
    fn = runpy.run_path(str(path))["debit_totals"]
    tests = {
        "empty": lambda: fn([]) == {},
        "mixed_currency_with_skip": lambda: fn([debit(6), debit(5), debit(3, "EUR"), debit(False, "GBP"), {"kind": "credit"}, {"kind": "Debit"}]) == {"USD": 11, "EUR": 3},
        "zero_creates_entry": lambda: fn([debit(0, "EUR")]) == {"EUR": 0},
        "reject_boolean": lambda: all(rejects(fn, [debit(v)]) for v in [True, False]),
        "reject_bad_or_missing_amount": lambda: all(rejects(fn, rows) for rows in [[debit(-1)], [debit(1.0)], [debit("1")], [{"kind": "debit", "currency": "EUR"}]]),
        "generator_and_unchanged_inputs": lambda: generator_unchanged(fn),
    }
    verdict = {"compiles": True}
    for check, test in tests.items():
        try:
            verdict[check] = (test() is True)
        except Exception as exc:
            verdict[check] = f"{type(exc).__name__}: {exc}"
    print(json.dumps(verdict))

if __name__ == "__main__":
    main(Path(sys.argv[1]))

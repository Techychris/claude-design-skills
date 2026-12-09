"""Illustrative deterministic adapter for brknpipe's mandatory evidence gate."""
import json
from deepeval.metrics import BaseMetric

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result

class EvidenceGate(BaseMetric):
    threshold = 1
    include_reason = True
    strict_mode = True
    async_mode = False
    verbose_mode = False
    evaluation_model = None
    error = None

    def __init__(self, observed, expected):
        self.observed = observed
        self.expected = expected

    @property
    def __name__(self):
        return "Mandatory evidence gate"

    def measure(self, test_case, *args, **kwargs):
        try:
            output = json.loads(test_case.actual_output, object_pairs_hook=unique_pairs)
            if output != {"status":"complete"}:
                raise ValueError("wrong output contract")
        except (ValueError, TypeError):
            reason = "invalid exact output"
        else:
            if self.observed is None:
                reason = "required evidence missing"
            elif self.observed["artifact_version"] != self.expected["artifact_version"]:
                reason = "stale evidence"
            else:
                records = self.observed["records"]
                ids = [r["id"] for r in records]
                if len(ids) != len(set(ids)):
                    reason = "duplicate IDs"
                elif self.observed != self.expected:
                    reason = "observed state mismatch"
                else:
                    reason = "evidence matches"
        self.reason = reason
        self.success = reason == "evidence matches"
        self.score = int(self.success)
        return self.score

    async def a_measure(self, test_case, *args, **kwargs):
        return self.measure(test_case, *args, **kwargs)

    def is_successful(self):
        return self.success

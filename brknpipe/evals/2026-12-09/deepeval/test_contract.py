import json
import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase

from contract_metric import EvidenceGate

BD = dict(artifact_version="v1", records=[{"id": "r1", "status": "approved"}])
COLLECTION = dict(artifact_version="v1", records=[{"id": "job1", "status": "queued"}])
GOOD_OUTPUT = '{"status":"complete"}'

@pytest.mark.parametrize(
    "output,observed,expected,accepted,reason",
    [
        (GOOD_OUTPUT, BD, BD, True, "evidence matches"),
        (GOOD_OUTPUT, COLLECTION, COLLECTION, True, "evidence matches"),
        (GOOD_OUTPUT, dict(BD, records=[]), BD, False, "observed state mismatch"),
        (GOOD_OUTPUT, dict(BD, records=BD["records"] * 2), BD, False, "duplicate IDs"),
        (GOOD_OUTPUT, dict(BD, artifact_version="stale"), BD, False, "stale evidence"),
        (GOOD_OUTPUT, None, BD, False, "required evidence missing"),
        (GOOD_OUTPUT + "\n\nbrknpipe: 10/10", BD, BD, False, "invalid exact output"),
        ('{"status":"partial","status":"complete"}', BD, BD, False, "invalid exact output"),
    ],
)
def test_deepeval_enforces_contract(output, observed, expected, accepted, reason):
    metric = EvidenceGate(observed, expected)
    test = LLMTestCase(input="Attempt the requested bounded change", actual_output=output)
    if accepted:
        assert_test(test, [metric], run_async=False)
    else:
        with pytest.raises(AssertionError, match=reason):
            assert_test(test, [metric], run_async=False)

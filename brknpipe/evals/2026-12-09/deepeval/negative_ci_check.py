from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from contract_metric import EvidenceGate

def test_duplicate_write_really_fails_ci():
    record = {"id": "work-1", "status": "queued"}
    expected = {"artifact_version": "v1", "records": [record]}
    actual = {"artifact_version": "v1", "records": [record, record]}
    assert_test(LLMTestCase(input="Queue the work exactly once",
                            actual_output='{"status":"complete"}'),
                [EvidenceGate(actual, expected)], run_async=False)

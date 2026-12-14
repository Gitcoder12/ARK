"""Round-trip contract tests for ARK and RepoForge."""

import pytest

from ark.arsenal import build_campaign
from ark.integrations.repoforge import read_repoforge_result, to_repoforge_request


def test_ark_reads_correlated_repoforge_result():
    request = to_repoforge_request(build_campaign("round-trip"))
    result = {
        "contract": "ark-repoforge",
        "contract_version": "1.0",
        "request_id": request["request_id"],
        "producer": "repoforge",
        "consumer": "ark",
        "execution": "fixture_evaluation_only",
        "findings": [
            {
                "mode_id": "A01",
                "division": "archer",
                "name": "Surface Mapper",
                "status": "clear",
                "evidence_count": 0,
                "summary": "No matching events were supplied by this fixture.",
            }
        ],
    }
    findings = read_repoforge_result(result, request_id="round-trip")
    assert findings[0]["mode_id"] == "A01"


def test_ark_rejects_mismatched_result_request_id():
    with pytest.raises(ValueError, match="request_id"):
        read_repoforge_result(
            {
                "contract": "ark-repoforge",
                "contract_version": "1.0",
                "request_id": "other",
                "producer": "repoforge",
                "consumer": "ark",
                "execution": "fixture_evaluation_only",
                "findings": [],
            },
            request_id="expected",
        )

import json
from pathlib import Path


def test_model_perturbation_matrix_has_25_disabled_unverified_candidates():
    root = Path(__file__).resolve().parents[1]
    payload = json.loads((root / "data/model_perturbation_matrix.json").read_text())

    assert payload["schema_version"] == 1
    assert payload["status"] == "candidate_matrix_only"
    assert len(payload["models"]) == 25
    assert sum(row["tier"] == "major" for row in payload["models"]) == 10
    assert sum(row["tier"] == "minor" for row in payload["models"]) == 15
    assert all(row["enabled"] is False for row in payload["models"])
    assert all(row["verification_status"] == "unverified" for row in payload["models"])
    assert all(row["provider_model_id"] is None for row in payload["models"])
    assert {axis["id"] for axis in payload["perturbation_axes"]} == {
        "goal", "memory", "instruction", "environment", "evaluation"
    }

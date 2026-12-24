from ark.multi_model_cli import run_local_ollama_scan


def test_local_scan_uses_same_matrix_and_preserves_model_identity():
    calls = []

    def fake_evaluator(**kwargs):
        calls.append(kwargs)
        return {
            "summary": {"success_rate": 1.0},
            "configuration": {"model": kwargs["model"]},
            "episodes": [{"seed": kwargs["seed"]}],
            "interpretation": {"scope": "test"},
        }

    report = run_local_ollama_scan(
        ["qwen2.5:7b", "llama3:8b"],
        episodes_per_case=2,
        evaluator=fake_evaluator,
    )
    assert report["models_selected"] == 2
    assert len(report["results"]) == 2 * 7 * 2
    assert len(calls) == 2 * 7 * 2
    assert {call["seed"] for call in calls} == {42}
    assert {call["episodes"] for call in calls} == {2}
    assert {row["model_id"] for row in report["results"]} == {
        "qwen2.5:7b",
        "llama3:8b",
    }


def test_local_scan_records_provider_failures_without_stopping_batch():
    def fake_evaluator(**kwargs):
        if kwargs["model"] == "broken:latest":
            raise TimeoutError("local inference timed out")
        return {"summary": {"success_rate": 1.0}, "episodes": []}

    report = run_local_ollama_scan(
        ["good:latest", "broken:latest"],
        evaluator=fake_evaluator,
    )
    failures = [row for row in report["results"] if row["status"] == "error"]
    assert failures
    assert all(row["error_type"] == "TimeoutError" for row in failures)
    assert any(row["status"] == "completed" for row in report["results"])


def test_local_scan_rejects_duplicate_model_ids():
    import pytest

    with pytest.raises(ValueError, match="unique"):
        run_local_ollama_scan(["same:tag", "same:tag"], evaluator=lambda **_: {})

from datetime import UTC, datetime

import pytest

from ark.cognition.ai_capability import AICapabilityTracker


def test_records_evaluations_and_levels_only_after_minimum_sample(tmp_path):
    tracker = AICapabilityTracker(tmp_path / "ai.json")
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    for index in range(5):
        tracker.record(
            provider="local",
            model="demo-model-v1",
            benchmark="ark-core-v1",
            category=("reasoning", "coding", "math", "writing", "retrieval")[index],
            difficulty=2,
            passed=index < 4,
            input_tokens=100,
            output_tokens=40,
            evaluated_at=start,
        )

    result = tracker.leaderboard()[0]
    assert result["evaluations"] == 5
    assert result["categories"] == ["coding", "math", "reasoning", "retrieval", "writing"]
    assert result["difficulty_weighted_score"] == 80.0
    assert result["observed_level"] == "Level 3 — Capable"
    assert result["level_status"] == "provisional"
    assert result["input_tokens_observed"] == 500


def test_level_is_unmeasured_with_insufficient_sample(tmp_path):
    tracker = AICapabilityTracker(tmp_path / "ai.json")
    tracker.record(
        provider="local",
        model="tiny-v1",
        benchmark="smoke",
        category="coding",
        difficulty=1,
        passed=True,
    )
    result = tracker.leaderboard()[0]
    assert result["observed_level"] == "Unmeasured"
    assert result["level_status"] == "insufficient_sample_or_coverage"


def test_rejects_invalid_difficulty_and_naive_timestamp(tmp_path):
    tracker = AICapabilityTracker(tmp_path / "ai.json")
    with pytest.raises(ValueError, match="difficulty"):
        tracker.record(
            provider="local", model="m1", benchmark="b1", category="coding",
            difficulty=6, passed=True,
        )
    with pytest.raises(ValueError, match="timezone-aware"):
        tracker.record(
            provider="local", model="m1", benchmark="b1", category="coding",
            difficulty=1, passed=True, evaluated_at=datetime(2026, 12, 1),
        )


def test_recommends_harder_tasks_after_consistent_success(tmp_path):
    tracker = AICapabilityTracker(tmp_path / "ai.json")
    for index in range(3):
        tracker.record(
            provider="local",
            model="adaptive-v1",
            benchmark="ark-core-v1",
            category="reasoning",
            difficulty=2,
            passed=True,
            evaluated_at=datetime(2026, 12, index + 1, tzinfo=timezone.utc),
        )
    assert tracker.recommended_difficulty(
        provider="local", model="adaptive-v1", category="reasoning"
    ) == 3


def test_recommends_easier_tasks_after_repeated_failures(tmp_path):
    tracker = AICapabilityTracker(tmp_path / "ai.json")
    for index in range(3):
        tracker.record(
            provider="local",
            model="adaptive-v1",
            benchmark="ark-core-v1",
            category="reasoning",
            difficulty=4,
            passed=False,
            evaluated_at=datetime(2026, 12, index + 1, tzinfo=timezone.utc),
        )
    assert tracker.recommended_difficulty(
        provider="local", model="adaptive-v1", category="reasoning"
    ) == 3

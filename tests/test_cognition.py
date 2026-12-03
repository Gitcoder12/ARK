from datetime import datetime, timezone

import pytest

from ark.cognition import CognitionTracker


def test_records_ai_assisted_work_and_schedules_retrieval(tmp_path):
    tracker = CognitionTracker(tmp_path / "events.json")
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)

    event = tracker.record_work(
        "Build an Azure Data Factory pipeline",
        ai_assisted=True,
        attempted_independently=True,
        explanation="A pipeline orchestrates linked activities.",
        confidence=4,
        now=start,
    )

    assert len(event["review_due"]) == 3
    assert tracker.due_reviews(now=datetime(2026, 12, 2, tzinfo=timezone.utc)) == [
        {
            "event_id": event["event_id"],
            "task": "Build an Azure Data Factory pipeline",
            "review_number": 1,
        }
    ]
    tracker.record_recall(
        event["event_id"],
        successful=True,
        now=datetime(2026, 12, 2, tzinfo=timezone.utc),
    )
    summary = tracker.summary()
    assert summary["tasks_recorded"] == 1
    assert summary["ai_assisted_share"] == 1.0
    assert summary["independent_attempt_share"] == 1.0
    assert summary["recall_success_rate"] == 1.0
    assert "medical assessment" in summary["interpretation"]


def test_rejects_invalid_confidence_and_naive_datetime(tmp_path):
    tracker = CognitionTracker(tmp_path / "events.json")
    with pytest.raises(ValueError, match="confidence"):
        tracker.record_work("task", ai_assisted=False, confidence=6)
    with pytest.raises(ValueError, match="timezone-aware"):
        tracker.record_work("task", ai_assisted=False, now=datetime(2026, 12, 1))

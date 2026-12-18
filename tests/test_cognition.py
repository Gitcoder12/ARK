from datetime import UTC, datetime

import pytest

from ark.cognition import CognitionTracker


def test_records_ai_assisted_work_and_schedules_retrieval(tmp_path):
    tracker = CognitionTracker(tmp_path / "events.json")
    start = datetime(2026, 12, 1, tzinfo=UTC)

    event = tracker.record_work(
        "Build an Azure Data Factory pipeline",
        ai_assisted=True,
        attempted_independently=True,
        explanation="A pipeline orchestrates linked activities.",
        confidence=4,
        now=start,
    )

    assert len(event["review_due"]) == 3
    assert tracker.due_reviews(now=datetime(2026, 12, 2, tzinfo=UTC)) == [
        {
            "event_id": event["event_id"],
            "task": "Build an Azure Data Factory pipeline",
            "review_number": 1,
        }
    ]
    tracker.record_recall(
        event["event_id"],
        successful=True,
        now=datetime(2026, 12, 2, tzinfo=UTC),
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


def _symlink_or_skip(link, target, *, target_is_directory=False):
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"symlinks are unavailable: {exc}")


def test_rejects_symlinked_ledger_and_parent_directory(tmp_path):
    target = tmp_path / "target.json"
    target.write_text("[]", encoding="utf-8")
    ledger_link = tmp_path / "events.json"
    _symlink_or_skip(ledger_link, target)

    with pytest.raises(ValueError, match="symlink"):
        CognitionTracker(ledger_link).summary()

    real_parent = tmp_path / "real-parent"
    real_parent.mkdir()
    parent_link = tmp_path / "linked-parent"
    _symlink_or_skip(parent_link, real_parent, target_is_directory=True)

    with pytest.raises(ValueError, match="symlink"):
        CognitionTracker(parent_link / "events.json").summary()

"""Track learning behaviours around AI-assisted work.

This module is deliberately local-first and non-diagnostic. It measures observable
habits (attempts, explain-backs and retrieval practice); it does not claim to measure
intelligence, diagnose cognitive decline, or judge a person's worth.
"""

# ruff: noqa: I001

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


REVIEW_INTERVAL_DAYS = (1, 3, 7)


def _reject_symlink_components(path: Path) -> None:
    """Reject symlinks in the ledger path before any filesystem operation."""
    for component in (path, *path.parents):
        if component.is_symlink():
            raise ValueError("cognition ledger path must not contain symlinks")


def _now(value: datetime | None = None) -> datetime:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return current.astimezone(UTC)


class CognitionTracker:
    """Persist user-controlled learning events to a local JSON ledger."""

    def __init__(self, ledger_path: str | Path | None = None) -> None:
        if ledger_path is None:
            base = Path(os.environ.get("ARK_HOME", Path.home() / ".ark"))
            ledger_path = base / "cognition" / "events.json"
        self.ledger_path = Path(ledger_path).expanduser().absolute()

    def _read(self) -> list[dict[str, Any]]:
        path = self.ledger_path
        _reject_symlink_components(path)
        if not path.exists():
            return []
        if not path.is_file() or path.stat().st_size > 5_000_000:
            raise ValueError("cognition ledger must be a file smaller than 5 MB")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("cognition ledger contains invalid JSON") from exc
        if not isinstance(payload, list) or any(not isinstance(item, dict) for item in payload):
            raise ValueError("cognition ledger has an unsupported format")
        return payload

    def _write(self, events: list[dict[str, Any]]) -> None:
        path = self.ledger_path
        _reject_symlink_components(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        _reject_symlink_components(path)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n",
                prefix=".ark-cognition-", suffix=".tmp",
                dir=path.parent, delete=False,
            ) as handle:
                temporary = handle.name
                json.dump(events, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def record_work(
        self,
        task: str,
        *,
        ai_assisted: bool,
        attempted_independently: bool = False,
        explanation: str | None = None,
        confidence: int | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Record completed work and schedule 1/3/7-day retrieval practice."""
        if not isinstance(task, str) or not task.strip() or len(task) > 500:
            raise ValueError("task must be 1-500 non-whitespace characters")
        if not isinstance(ai_assisted, bool) or not isinstance(attempted_independently, bool):
            raise ValueError("AI and independent-attempt flags must be booleans")
        if explanation is not None and (
            not isinstance(explanation, str) or len(explanation) > 8000
        ):
            raise ValueError("explanation must be text of at most 8000 characters")
        if confidence is not None and (
            isinstance(confidence, bool)
            or not isinstance(confidence, int)
            or not 1 <= confidence <= 5
        ):
            raise ValueError("confidence must be an integer from 1 to 5")
        timestamp = _now(now)
        review_due = [
            (timestamp + timedelta(days=days)).isoformat()
            for days in REVIEW_INTERVAL_DAYS
        ]
        event = {
            "event_id": uuid.uuid4().hex,
            "type": "work_completed",
            "task": task.strip(),
            "ai_assisted": ai_assisted,
            "attempted_independently": attempted_independently,
            "explanation": explanation.strip() if explanation else None,
            "confidence": confidence,
            "created_at": timestamp.isoformat(),
            "review_due": review_due,
            "recalls": [],
        }
        events = self._read()
        events.append(event)
        self._write(events)
        return event

    def record_recall(
        self, event_id: str, *, successful: bool, now: datetime | None = None
    ) -> dict[str, Any]:
        """Record a retrieval-practice attempt for a previously completed task."""
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id is required")
        if not isinstance(successful, bool):
            raise ValueError("successful must be a boolean")
        events = self._read()
        target = next(
            (
                item
                for item in events
                if item.get("event_id") == event_id
                and item.get("type") == "work_completed"
            ),
            None,
        )
        if target is None:
            raise ValueError("completed-work event was not found")
        recall = {"successful": successful, "recorded_at": _now(now).isoformat()}
        target.setdefault("recalls", []).append(recall)
        self._write(events)
        return recall

    def due_reviews(self, *, now: datetime | None = None) -> list[dict[str, Any]]:
        """Return tasks with a scheduled review due and not yet attempted."""
        current = _now(now)
        due: list[dict[str, Any]] = []
        for event in self._read():
            if event.get("type") != "work_completed":
                continue
            recalls = event.get("recalls", [])
            reviewed = len(recalls) if isinstance(recalls, list) else 0
            schedule = event.get("review_due", [])
            if reviewed < len(schedule) and schedule[reviewed] <= current.isoformat():
                due.append(
                    {
                        "event_id": event["event_id"],
                        "task": event["task"],
                        "review_number": reviewed + 1,
                    }
                )
        return due

    def summary(self) -> dict[str, Any]:
        """Summarise behaviours without inventing a single 'brain rot' score."""
        events = [item for item in self._read() if item.get("type") == "work_completed"]
        recalls = [recall for item in events for recall in item.get("recalls", [])]
        total = len(events)
        return {
            "tasks_recorded": total,
            "ai_assisted_tasks": sum(bool(item.get("ai_assisted")) for item in events),
            "independent_attempts": sum(
                bool(item.get("attempted_independently")) for item in events
            ),
            "explain_backs": sum(bool(item.get("explanation")) for item in events),
            "recall_attempts": len(recalls),
            "successful_recalls": sum(bool(item.get("successful")) for item in recalls),
            "ai_assisted_share": (
                round(sum(bool(item.get("ai_assisted")) for item in events) / total, 3)
                if total else None
            ),
            "independent_attempt_share": (
                round(sum(bool(item.get("attempted_independently")) for item in events) / total, 3)
                if total else None
            ),
            "explain_back_share": (
                round(sum(bool(item.get("explanation")) for item in events) / total, 3)
                if total else None
            ),
            "recall_success_rate": (
                round(sum(bool(item.get("successful")) for item in recalls) / len(recalls), 3)
                if recalls else None
            ),
            "interpretation": (
                "Behavioural self-tracking only; not a cognitive or medical assessment."
            ),
        }

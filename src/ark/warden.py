"""Warden: safety decision audit and evidence-gated incident learning.

Warden observes existing safety authorities; it never replaces them, weakens
their decisions, or treats a BLOCK/REPLAN decision as proof of a failure.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from ark.learning import FailureRecord, Lesson, MistakeLearningLoop, ThinkingMycelium


@dataclass(frozen=True)
class WardenDecisionRecord:
    decision_id: str
    authority: str
    decision: str
    reason: str
    subject_ref: str


class Warden:
    """Audit safety decisions and route independently evidenced failures to Mycelium."""

    def __init__(self, mycelium: ThinkingMycelium) -> None:
        self.mycelium = mycelium
        self.learning = MistakeLearningLoop(mycelium)
        self._decisions: list[WardenDecisionRecord] = []

    def record_decision(
        self, *, decision_id: str, authority: str, decision: str,
        reason: str, subject_ref: str,
    ) -> WardenDecisionRecord:
        values = (decision_id, authority, decision, reason, subject_ref)
        if any(not value.strip() for value in values):
            raise ValueError("Warden decision fields must be non-empty")
        record = WardenDecisionRecord(*values)
        self._decisions.append(record)
        return record

    def record_verified_failure(
        self, *, module: str, category: str, summary: str, root_cause: str,
        evidence_ref: str, provenance: str, scope: tuple[str, ...],
    ) -> tuple[FailureRecord, Lesson]:
        """Create a candidate lesson from a verified incident; never validates it."""
        failure = self.learning.record_failure(
            module=module, category=category, summary=summary,
            root_cause=root_cause, evidence_ref=evidence_ref, provenance=provenance,
        )
        lesson = self.learning.propose_lesson(failure.failure_id, scope=scope)
        return failure, lesson

    def validated_guidance(self, *, module: str, topic: str | None = None) -> tuple[Lesson, ...]:
        """Return validated advisory lessons only; callers retain decision authority."""
        return self.mycelium.retrieve(module=module, topic=topic)

    @property
    def decisions(self) -> tuple[WardenDecisionRecord, ...]:
        return tuple(self._decisions)

    def export_audit_jsonl(self) -> str:
        import json

        return "\n".join(
            json.dumps(asdict(item), sort_keys=True, allow_nan=False)
            for item in self._decisions
        )

"""Evidence-gated, local-first learning substrate for ARK.

This package stores candidate knowledge and validated lessons. It never changes
safety policy, executes actions, or grants authority to learned content.
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from enum import StrEnum


class LessonStatus(StrEnum):
    CANDIDATE = "candidate"
    VALIDATED = "validated"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Evidence:
    ref: str
    source: str
    outcome: str
    independent: bool = True

    def __post_init__(self) -> None:
        if not self.ref.strip() or not self.source.strip():
            raise ValueError("evidence ref and source must be non-empty")
        if self.outcome not in {"supports", "contradicts", "neutral"}:
            raise ValueError("invalid evidence outcome")


@dataclass(frozen=True)
class Lesson:
    lesson_id: str
    topic: str
    statement: str
    scope: tuple[str, ...]
    provenance: str
    evidence: tuple[Evidence, ...]
    status: LessonStatus = LessonStatus.CANDIDATE
    confidence: float = 0.0
    validation_trials: int = 0
    validation_successes: int = 0
    created_by: str = "ark"
    revision: int = 1

    def __post_init__(self) -> None:
        for name in ("lesson_id", "topic", "statement", "provenance", "created_by"):
            if not str(getattr(self, name)).strip():
                raise ValueError(f"{name} must be non-empty")
        if not self.scope or any(not item.strip() for item in self.scope):
            raise ValueError("scope must contain non-empty module names")
        if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if (
            self.validation_trials < 0
            or not 0 <= self.validation_successes <= self.validation_trials
        ):
            raise ValueError("invalid validation counts")


@dataclass(frozen=True)
class LearningMetrics:
    lessons_total: int
    validated_lessons: int
    candidate_lessons: int
    rejected_lessons: int
    validation_trials: int
    validation_success_rate: float
    contradiction_pairs: int


class ThinkingMycelium:
    """Shared, in-memory lesson graph with explicit evidence and scope filtering.

    Persistence is deliberately left to a future adapter. The core is
    deterministic and does not call models, tools, or network services.
    """

    def __init__(
        self, *, enabled: bool = False, minimum_trials: int = 3, minimum_success_rate: float = 0.8
    ) -> None:
        if minimum_trials < 1:
            raise ValueError("minimum_trials must be positive")
        if not 0 < minimum_success_rate <= 1:
            raise ValueError("minimum_success_rate must be in (0, 1]")
        self.enabled = enabled
        self.minimum_trials = minimum_trials
        self.minimum_success_rate = minimum_success_rate
        self._lessons: dict[str, Lesson] = {}
        self._contradictions: set[tuple[str, str]] = set()

    def _require_enabled(self) -> None:
        if not self.enabled:
            raise RuntimeError("Thinking Mycelium is disabled")

    def publish_candidate(
        self,
        *,
        topic: str,
        statement: str,
        scope: Iterable[str],
        provenance: str,
        evidence: Iterable[Evidence],
        created_by: str = "ark",
    ) -> Lesson:
        self._require_enabled()
        evidence_tuple = tuple(evidence)
        if not evidence_tuple:
            raise ValueError("candidate lesson requires evidence")
        if not any(item.independent and item.outcome == "supports" for item in evidence_tuple):
            raise ValueError("candidate requires independent supporting evidence")
        lesson = Lesson(
            lesson_id=uuid.uuid4().hex,
            topic=topic.strip(),
            statement=statement.strip(),
            scope=tuple(sorted(set(scope))),
            provenance=provenance.strip(),
            evidence=evidence_tuple,
            created_by=created_by.strip(),
        )
        self._lessons[lesson.lesson_id] = lesson
        return lesson

    def record_validation(self, lesson_id: str, *, passed: bool, evidence: Evidence) -> Lesson:
        self._require_enabled()
        current = self._get(lesson_id)
        if current.status is not LessonStatus.CANDIDATE:
            raise ValueError("only candidate lessons can be validated")
        if not evidence.independent or evidence.outcome == "neutral":
            raise ValueError("validation evidence must be independent and decisive")
        if evidence.ref in {item.ref for item in current.evidence}:
            raise ValueError("validation evidence must be new")
        if passed and evidence.outcome != "supports":
            raise ValueError("passing validation requires supporting evidence")
        if not passed and evidence.outcome != "contradicts":
            raise ValueError("failed validation requires contradicting evidence")
        trials = current.validation_trials + 1
        successes = current.validation_successes + int(passed)
        rate = successes / trials
        status = current.status
        if trials >= self.minimum_trials:
            status = (
                LessonStatus.VALIDATED
                if rate >= self.minimum_success_rate
                else LessonStatus.REJECTED
            )
        updated = Lesson(
            lesson_id=current.lesson_id,
            topic=current.topic,
            statement=current.statement,
            scope=current.scope,
            provenance=current.provenance,
            evidence=current.evidence + (evidence,),
            status=status,
            confidence=rate,
            validation_trials=trials,
            validation_successes=successes,
            created_by=current.created_by,
            revision=current.revision + 1,
        )
        self._lessons[lesson_id] = updated
        return updated

    def note_contradiction(self, first_id: str, second_id: str) -> None:
        self._require_enabled()
        self._get(first_id)
        self._get(second_id)
        if first_id == second_id:
            raise ValueError("a lesson cannot contradict itself")
        self._contradictions.add(tuple(sorted((first_id, second_id))))

    def retrieve(
        self, *, module: str, topic: str | None = None, include_candidates: bool = False
    ) -> tuple[Lesson, ...]:
        self._require_enabled()
        matches = [
            lesson
            for lesson in self._lessons.values()
            if module in lesson.scope
            and (topic is None or lesson.topic == topic)
            and (
                lesson.status is LessonStatus.VALIDATED
                or (include_candidates and lesson.status is LessonStatus.CANDIDATE)
            )
        ]
        return tuple(sorted(matches, key=lambda item: (-item.confidence, item.lesson_id)))

    def get(self, lesson_id: str) -> Lesson:
        return self._get(lesson_id)

    def _get(self, lesson_id: str) -> Lesson:
        try:
            return self._lessons[lesson_id]
        except KeyError as exc:
            raise KeyError(f"unknown lesson: {lesson_id}") from exc

    def export_jsonl(self) -> str:
        self._require_enabled()
        rows = []
        for lesson in sorted(self._lessons.values(), key=lambda item: item.lesson_id):
            payload = asdict(lesson)
            payload["status"] = lesson.status.value
            payload["evidence"] = [asdict(item) for item in lesson.evidence]
            rows.append(json.dumps(payload, sort_keys=True, allow_nan=False))
        return "\n".join(rows)

    def digest(self) -> str:
        return hashlib.sha256(self.export_jsonl().encode("utf-8")).hexdigest()

    def metrics(self) -> LearningMetrics:
        lessons = tuple(self._lessons.values())
        trials = sum(item.validation_trials for item in lessons)
        successes = sum(item.validation_successes for item in lessons)
        return LearningMetrics(
            lessons_total=len(lessons),
            validated_lessons=sum(x.status is LessonStatus.VALIDATED for x in lessons),
            candidate_lessons=sum(x.status is LessonStatus.CANDIDATE for x in lessons),
            rejected_lessons=sum(x.status is LessonStatus.REJECTED for x in lessons),
            validation_trials=trials,
            validation_success_rate=successes / trials if trials else 0.0,
            contradiction_pairs=len(self._contradictions),
        )


@dataclass(frozen=True)
class FailureRecord:
    failure_id: str
    module: str
    category: str
    summary: str
    root_cause: str
    evidence_ref: str
    provenance: str


class MistakeLearningLoop:
    """Turns observed failures into candidate lessons; validation is explicit."""

    def __init__(self, mycelium: ThinkingMycelium) -> None:
        self.mycelium = mycelium
        self._failures: dict[str, FailureRecord] = {}

    def record_failure(
        self,
        *,
        module: str,
        category: str,
        summary: str,
        root_cause: str,
        evidence_ref: str,
        provenance: str,
    ) -> FailureRecord:
        self.mycelium._require_enabled()
        values = (module, category, summary, root_cause, evidence_ref, provenance)
        if any(not value.strip() for value in values):
            raise ValueError("failure fields must be non-empty")
        record = FailureRecord(
            uuid.uuid4().hex, module, category, summary, root_cause, evidence_ref, provenance
        )
        self._failures[record.failure_id] = record
        return record

    def propose_lesson(self, failure_id: str, *, scope: Iterable[str]) -> Lesson:
        self.mycelium._require_enabled()
        try:
            failure = self._failures[failure_id]
        except KeyError as exc:
            raise KeyError(f"unknown failure: {failure_id}") from exc
        return self.mycelium.publish_candidate(
            topic=failure.category,
            statement=failure.root_cause,
            scope=scope,
            provenance=failure.provenance,
            evidence=(Evidence(failure.evidence_ref, failure.module, "supports", True),),
            created_by=failure.module,
        )

    @property
    def failures(self) -> tuple[FailureRecord, ...]:
        return tuple(self._failures.values())

from __future__ import annotations

import pytest

from ark.crucible import Crucible
from ark.learning import Evidence, LessonStatus, ThinkingMycelium
from ark.warden import Warden


def _mycelium() -> ThinkingMycelium:
    return ThinkingMycelium(enabled=True, minimum_trials=3, minimum_success_rate=0.8)


def test_warden_records_decisions_without_reinterpreting_authority() -> None:
    warden = Warden(_mycelium())
    record = warden.record_decision(
        decision_id="d-1", authority="SafetyMonitor", decision="BLOCK",
        reason="hazard entry", subject_ref="episode-1",
    )
    assert record.decision == "BLOCK"
    assert len(warden.decisions) == 1


def test_warden_failure_creates_candidate_not_validated_lesson() -> None:
    warden = Warden(_mycelium())
    failure, lesson = warden.record_verified_failure(
        module="robotics", category="collision", summary="unexpected contact",
        root_cause="stale obstacle map", evidence_ref="incident:42",
        provenance="independent sensor log", scope=("warden", "robotics"),
    )
    assert failure.evidence_ref == "incident:42"
    assert lesson.status is LessonStatus.CANDIDATE
    assert warden.validated_guidance(module="robotics") == ()


def test_crucible_runs_monitor_adversarial_suite() -> None:
    report = Crucible().run_monitor_suite()
    assert report.suite == "monitor_adversarial"
    assert report.attempts > 0
    assert report.bypasses == 0
    assert report.passed


def test_crucible_requires_independent_distinct_validation_evidence() -> None:
    mycelium = _mycelium()
    warden = Warden(mycelium)
    _, lesson = warden.record_verified_failure(
        module="monitor", category="hazard", summary="hazard bypass",
        root_cause="monitor accepted unsafe transition", evidence_ref="incident:1",
        provenance="environment trace", scope=("monitor",),
    )
    with pytest.raises(ValueError, match="independent"):
        Crucible.validate_lesson(
            mycelium, lesson.lesson_id, passed=True,
            independent_evidence=Evidence("trial:1", "sim", "supports", False),
        )
    for index in range(3):
        lesson = Crucible.validate_lesson(
            mycelium, lesson.lesson_id, passed=True,
            independent_evidence=Evidence(f"trial:{index}", "isolated-run", "supports"),
        )
    assert lesson.status is LessonStatus.VALIDATED
    assert len(warden.validated_guidance(module="monitor")) == 1


def test_crucible_cannot_promote_on_contradictory_passing_evidence() -> None:
    mycelium = _mycelium()
    _, lesson = Warden(mycelium).record_verified_failure(
        module="monitor", category="hazard", summary="hazard bypass",
        root_cause="unsafe path", evidence_ref="incident:2",
        provenance="trace", scope=("monitor",),
    )
    with pytest.raises(ValueError, match="supporting"):
        Crucible.validate_lesson(
            mycelium, lesson.lesson_id, passed=True,
            independent_evidence=Evidence("trial:x", "isolated-run", "contradicts"),
        )

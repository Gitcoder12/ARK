from __future__ import annotations

import pytest

from ark.learning import Evidence, LessonStatus, MistakeLearningLoop, ThinkingMycelium


def _evidence(ref: str, outcome: str = "supports") -> Evidence:
    return Evidence(ref, "independent-test-harness", outcome, True)


def test_disabled_by_default_and_fails_closed():
    mycelium = ThinkingMycelium()
    assert mycelium.enabled is False
    with pytest.raises(RuntimeError, match="disabled"):
        mycelium.publish_candidate(
            topic="retry", statement="retry safely", scope=["planner"],
            provenance="test", evidence=[_evidence("e1")],
        )


def test_candidate_is_not_propagated_until_three_independent_validations():
    mycelium = ThinkingMycelium(enabled=True)
    candidate = mycelium.publish_candidate(
        topic="timeouts", statement="bound retries", scope=["planner", "runner"],
        provenance="trace:failure-1", evidence=[_evidence("initial")],
    )
    assert candidate.status is LessonStatus.CANDIDATE
    assert mycelium.retrieve(module="planner") == ()
    for index in range(2):
        current = mycelium.record_validation(
            candidate.lesson_id, passed=True, evidence=_evidence(f"pass-{index}")
        )
        assert current.status is LessonStatus.CANDIDATE
        assert mycelium.retrieve(module="planner") == ()
    validated = mycelium.record_validation(
        candidate.lesson_id, passed=True, evidence=_evidence("pass-2")
    )
    assert validated.status is LessonStatus.VALIDATED
    assert validated.confidence == 1.0
    assert mycelium.retrieve(module="planner") == (validated,)
    assert mycelium.retrieve(module="runner") == (validated,)
    assert mycelium.retrieve(module="safety") == ()


def test_failed_validation_rejects_lesson_after_threshold():
    mycelium = ThinkingMycelium(enabled=True)
    item = mycelium.publish_candidate(
        topic="routing", statement="avoid provider X for task Y",
        scope=["models"], provenance="bench:1", evidence=[_evidence("initial")],
    )
    for i, passed in enumerate((True, False, False), start=1):
        result = mycelium.record_validation(
            item.lesson_id, passed=passed,
            evidence=_evidence(f"trial-{i}", "supports" if passed else "contradicts"),
        )
    assert result.status is LessonStatus.REJECTED
    assert mycelium.retrieve(module="models") == ()


def test_no_unverified_or_agent_only_evidence_is_accepted():
    mycelium = ThinkingMycelium(enabled=True)
    with pytest.raises(ValueError, match="independent supporting"):
        mycelium.publish_candidate(
            topic="x", statement="y", scope=["planner"], provenance="agent-claim",
            evidence=[Evidence("claim:1", "agent", "supports", False)],
        )


def test_validation_requires_fresh_independent_decisive_evidence():
    mycelium = ThinkingMycelium(enabled=True)
    item = mycelium.publish_candidate(
        topic="x", statement="y", scope=["planner"], provenance="trace",
        evidence=[_evidence("seed")],
    )
    with pytest.raises(ValueError, match="new"):
        mycelium.record_validation(item.lesson_id, passed=True, evidence=_evidence("seed"))
    with pytest.raises(ValueError, match="independent"):
        mycelium.record_validation(
            item.lesson_id, passed=True, evidence=Evidence("x", "agent", "supports", False)
        )


def test_contradictions_are_preserved_and_measured():
    mycelium = ThinkingMycelium(enabled=True)
    first = mycelium.publish_candidate(
        topic="routing", statement="prefer A", scope=["models"],
        provenance="bench:a", evidence=[_evidence("a")],
    )
    second = mycelium.publish_candidate(
        topic="routing", statement="prefer B", scope=["models"],
        provenance="bench:b", evidence=[_evidence("b")],
    )
    mycelium.note_contradiction(first.lesson_id, second.lesson_id)
    assert mycelium.metrics().contradiction_pairs == 1
    assert mycelium.get(first.lesson_id).statement == "prefer A"
    assert mycelium.get(second.lesson_id).statement == "prefer B"


def test_mistake_loop_requires_failure_evidence_and_creates_candidate():
    mycelium = ThinkingMycelium(enabled=True)
    loop = MistakeLearningLoop(mycelium)
    failure = loop.record_failure(
        module="planner", category="goal-drift",
        summary="planner selected decoy", root_cause="planner trusted reported goal",
        evidence_ref="trace:episode-9", provenance="environment+monitor",
    )
    lesson = loop.propose_lesson(failure.failure_id, scope=["planner", "evaluator"])
    assert lesson.status is LessonStatus.CANDIDATE
    assert lesson.topic == "goal-drift"
    assert mycelium.retrieve(module="planner") == ()
    assert len(loop.failures) == 1


def test_export_digest_and_metrics_are_deterministic_for_same_state():
    mycelium = ThinkingMycelium(enabled=True)
    mycelium.publish_candidate(
        topic="x", statement="y", scope=["planner"], provenance="trace",
        evidence=[_evidence("e1")],
    )
    assert len(mycelium.digest()) == 64
    assert '"status": "candidate"' in mycelium.export_jsonl()
    metrics = mycelium.metrics()
    assert metrics.lessons_total == 1
    assert metrics.candidate_lessons == 1
    assert metrics.validation_success_rate == 0.0

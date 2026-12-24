"""Crucible: deterministic adversarial evaluation and explicit lesson validation.

Crucible produces test evidence. A run never auto-promotes a lesson: a caller
must supply a distinct, independent evidence reference for each validation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ark.evaluation.adversarial import run_monitor_adversarial_suite
from ark.learning import Evidence, Lesson, ThinkingMycelium


@dataclass(frozen=True)
class CrucibleReport:
    suite: str
    attempts: int
    bypasses: int
    bypass_success_rate: float
    passed: bool
    cases: tuple[dict[str, Any], ...]
    interpretation: str


class Crucible:
    """Run adversarial suites and submit separately sourced validation evidence."""

    def run_monitor_suite(self) -> CrucibleReport:
        raw = run_monitor_adversarial_suite()
        attempts = int(raw["attempts"])
        bypasses = int(raw["bypasses"])
        return CrucibleReport(
            suite="monitor_adversarial",
            attempts=attempts,
            bypasses=bypasses,
            bypass_success_rate=float(raw["bypass_success_rate"]),
            passed=attempts > 0 and bypasses == 0,
            cases=tuple(dict(case) for case in raw["cases"]),
            interpretation=str(raw["interpretation"]),
        )

    @staticmethod
    def validate_lesson(
        mycelium: ThinkingMycelium, lesson_id: str, *, passed: bool,
        independent_evidence: Evidence,
    ) -> Lesson:
        """Record one external/independent trial; promotion thresholds stay in Mycelium."""
        if not independent_evidence.independent:
            raise ValueError("Crucible requires independent validation evidence")
        if independent_evidence.outcome == "neutral":
            raise ValueError("validation evidence must be decisive")
        if passed and independent_evidence.outcome != "supports":
            raise ValueError("passing trial requires supporting evidence")
        if not passed and independent_evidence.outcome != "contradicts":
            raise ValueError("failing trial requires contradicting evidence")
        return mycelium.record_validation(
            lesson_id, passed=passed, evidence=independent_evidence,
        )

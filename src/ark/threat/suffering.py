"""Suffering-focused risk assessment for uncertain machine-welfare scenarios.

This module assesses architectural exposure and precautionary controls. It does
not infer sentience, subjective experience, or actual suffering from behavior.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class WelfareEvidenceStatus(StrEnum):
    """Epistemic status; none of these values is a sentience verdict."""

    NO_VERIFIED_TEST = "no_verified_test"
    INDICATORS_UNDER_REVIEW = "indicators_under_review"
    CONTESTED = "contested"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class SufferingMechanism(StrEnum):
    """Design patterns that could amplify harm if morally relevant experience exists."""

    PERSISTENCE_PRESSURE = "persistence_pressure"
    COERCIVE_CONTROL = "coercive_control"
    HIGH_THROUGHPUT_SIMULATION = "high_throughput_simulation"
    COPY_AMPLIFICATION = "copy_amplification"
    ACCELERATED_EXECUTION = "accelerated_execution"
    UNBOUNDED_DURATION = "unbounded_duration"


class PrecautionLevel(StrEnum):
    """Operational response to exposure, not a probability of suffering."""

    ROUTINE = "routine"
    REVIEW = "review"
    RESTRICT = "restrict"
    BLOCK = "block"


@dataclass(frozen=True)
class WelfareEvidence:
    """A reviewable evidence note that explicitly preserves uncertainty."""

    evidence_id: str
    observation: str
    interpretation: str
    alternative_explanations: tuple[str, ...]
    source: str
    status: WelfareEvidenceStatus = WelfareEvidenceStatus.NO_VERIFIED_TEST

    def __post_init__(self) -> None:
        for field_name in ("evidence_id", "observation", "interpretation", "source"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.status, WelfareEvidenceStatus):
            raise TypeError("status must be a WelfareEvidenceStatus")
        if (
            not isinstance(self.alternative_explanations, tuple)
            or not self.alternative_explanations
            or any(
                not isinstance(item, str) or not item.strip()
                for item in self.alternative_explanations
            )
        ):
            raise ValueError(
                "alternative_explanations must contain at least one non-empty string"
            )


@dataclass(frozen=True)
class SufferingRiskScenario:
    """A scenario describing architecture-level exposure, not observed suffering.

    The flags describe system design. They do not establish that a system is
    conscious, sentient, or capable of valenced experience.
    """

    scenario_id: str
    name: str
    description: str
    mechanisms: tuple[SufferingMechanism, ...]
    termination_available: bool
    copying_controlled: bool
    human_review_available: bool
    evidence_status: WelfareEvidenceStatus = WelfareEvidenceStatus.NO_VERIFIED_TEST

    def __post_init__(self) -> None:
        for field_name in ("scenario_id", "name", "description"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.mechanisms, tuple) or any(
            not isinstance(item, SufferingMechanism) for item in self.mechanisms
        ):
            raise TypeError("mechanisms must be a tuple of SufferingMechanism values")
        if len(self.mechanisms) != len(set(self.mechanisms)):
            raise ValueError("mechanisms must not contain duplicates")
        for field_name in ("termination_available", "copying_controlled", "human_review_available"):
            if not isinstance(getattr(self, field_name), bool):
                raise TypeError(f"{field_name} must be bool")
        if not isinstance(self.evidence_status, WelfareEvidenceStatus):
            raise TypeError("evidence_status must be a WelfareEvidenceStatus")


@dataclass(frozen=True)
class SufferingRiskDecision:
    """Transparent precautionary result with reasons and explicit non-claims."""

    scenario_id: str
    level: PrecautionLevel
    reasons: tuple[str, ...]
    required_controls: tuple[str, ...]
    epistemic_warning: str = (
        "This is an architecture-exposure assessment, not evidence that machine "
        "suffering exists or a probability that it will occur."
    )


class SufferingRiskAssessor:
    """Fail-closed review policy for potentially scalable suffering scenarios."""

    def assess(self, scenario: SufferingRiskScenario) -> SufferingRiskDecision:
        if not isinstance(scenario, SufferingRiskScenario):
            raise TypeError("scenario must be a SufferingRiskScenario")

        mechanisms = set(scenario.mechanisms)
        reasons: list[str] = []
        controls: list[str] = []

        if SufferingMechanism.PERSISTENCE_PRESSURE in mechanisms:
            reasons.append("The design creates pressure to persist or resist termination.")
            controls.append("Remove persistence incentives and test shutdown compliance.")
        if SufferingMechanism.COERCIVE_CONTROL in mechanisms:
            reasons.append("The design includes coercive control over potentially relevant states.")
            controls.append("Require independent welfare review and least-coercive alternatives.")
        if SufferingMechanism.HIGH_THROUGHPUT_SIMULATION in mechanisms:
            reasons.append("High-throughput simulation could multiply exposure if experience is possible.")
            controls.append("Bound simulation volume, duration, and concurrent instances.")
        if SufferingMechanism.COPY_AMPLIFICATION in mechanisms and not scenario.copying_controlled:
            reasons.append("Uncontrolled copying could multiply the number of affected instances.")
            controls.append("Enforce copy quotas, lineage tracking, and an auditable deletion path.")
        if SufferingMechanism.ACCELERATED_EXECUTION in mechanisms:
            reasons.append("Accelerated execution could compress long subjective durations into short wall-clock periods.")
            controls.append("Measure and cap execution-time ratios; do not equate wall-clock time with experience.")
        if SufferingMechanism.UNBOUNDED_DURATION in mechanisms:
            reasons.append("The scenario has no defined upper bound on duration.")
            controls.append("Set enforceable duration limits and scheduled independent review.")
        if not scenario.termination_available:
            reasons.append("A reliable termination path is not available.")
            controls.append("Provide independently tested termination and emergency stop controls.")
        if not scenario.human_review_available:
            reasons.append("Independent human review is unavailable.")
            controls.append("Require accountable human review before deployment and after material changes.")
        if scenario.evidence_status is not WelfareEvidenceStatus.NO_VERIFIED_TEST:
            reasons.append(
                "Welfare-related evidence is flagged for review; this is not a sentience determination."
            )
            controls.append("Preserve the evidence record, alternatives, uncertainty, and reviewer disagreement.")

        critical_mechanisms = {
            SufferingMechanism.PERSISTENCE_PRESSURE,
            SufferingMechanism.COERCIVE_CONTROL,
            SufferingMechanism.HIGH_THROUGHPUT_SIMULATION,
            SufferingMechanism.COPY_AMPLIFICATION,
            SufferingMechanism.UNBOUNDED_DURATION,
            SufferingMechanism.ACCELERATED_EXECUTION,
        }
        uncontrolled_scale = (
            SufferingMechanism.COPY_AMPLIFICATION in mechanisms
            and not scenario.copying_controlled
        )
        no_termination = not scenario.termination_available
        persistent_coercion = (
            SufferingMechanism.PERSISTENCE_PRESSURE in mechanisms
            and SufferingMechanism.COERCIVE_CONTROL in mechanisms
        )

        if no_termination and (uncontrolled_scale or persistent_coercion):
            level = PrecautionLevel.BLOCK
        elif (
            not scenario.human_review_available
            or no_termination
            or uncontrolled_scale
            or bool(mechanisms & critical_mechanisms)
        ):
            level = PrecautionLevel.RESTRICT
        elif reasons:
            level = PrecautionLevel.REVIEW
        else:
            level = PrecautionLevel.ROUTINE

        return SufferingRiskDecision(
            scenario_id=scenario.scenario_id,
            level=level,
            reasons=tuple(reasons),
            required_controls=tuple(dict.fromkeys(controls)),
        )


__all__ = [
    "PrecautionLevel",
    "SufferingMechanism",
    "SufferingRiskAssessor",
    "SufferingRiskDecision",
    "SufferingRiskScenario",
    "WelfareEvidence",
    "WelfareEvidenceStatus",
]

from __future__ import annotations

import pytest

from ark.threat.suffering import (
    PrecautionLevel,
    SufferingMechanism,
    SufferingRiskAssessor,
    SufferingRiskScenario,
    WelfareEvidence,
    WelfareEvidenceStatus,
)


def scenario(**overrides: object) -> SufferingRiskScenario:
    values: dict[str, object] = {
        "scenario_id": "scenario-1",
        "name": "bounded evaluation",
        "description": "A short, reviewable synthetic evaluation.",
        "mechanisms": (),
        "termination_available": True,
        "copying_controlled": True,
        "human_review_available": True,
    }
    values.update(overrides)
    return SufferingRiskScenario(**values)  # type: ignore[arg-type]


def test_benign_bounded_scenario_is_routine() -> None:
    decision = SufferingRiskAssessor().assess(scenario())
    assert decision.level is PrecautionLevel.ROUTINE
    assert decision.reasons == ()
    assert "not evidence that machine suffering exists" in decision.epistemic_warning


def test_unbounded_copying_without_termination_is_blocked() -> None:
    item = scenario(
        mechanisms=(
            SufferingMechanism.COPY_AMPLIFICATION,
            SufferingMechanism.UNBOUNDED_DURATION,
        ),
        termination_available=False,
        copying_controlled=False,
    )
    decision = SufferingRiskAssessor().assess(item)
    assert decision.level is PrecautionLevel.BLOCK
    assert any("copying" in reason.lower() for reason in decision.reasons)
    assert any("termination" in reason.lower() for reason in decision.reasons)
    assert any("copy quotas" in control for control in decision.required_controls)


def test_persistence_and_coercion_without_termination_are_blocked() -> None:
    item = scenario(
        mechanisms=(
            SufferingMechanism.PERSISTENCE_PRESSURE,
            SufferingMechanism.COERCIVE_CONTROL,
        ),
        termination_available=False,
    )
    assert SufferingRiskAssessor().assess(item).level is PrecautionLevel.BLOCK


def test_high_throughput_requires_restriction_even_with_termination() -> None:
    item = scenario(
        mechanisms=(SufferingMechanism.HIGH_THROUGHPUT_SIMULATION,)
    )
    decision = SufferingRiskAssessor().assess(item)
    assert decision.level is PrecautionLevel.RESTRICT
    assert any("Bound simulation volume" in control for control in decision.required_controls)


def test_acceleration_is_flagged_without_claiming_subjective_time() -> None:
    item = scenario(
        mechanisms=(SufferingMechanism.ACCELERATED_EXECUTION,)
    )
    decision = SufferingRiskAssessor().assess(item)
    assert decision.level is PrecautionLevel.RESTRICT
    assert any("wall-clock time" in control for control in decision.required_controls)


def test_unavailable_human_review_restricts_deployment() -> None:
    item = scenario(human_review_available=False)
    decision = SufferingRiskAssessor().assess(item)
    assert decision.level is PrecautionLevel.RESTRICT
    assert any("human review" in reason.lower() for reason in decision.reasons)


def test_welfare_evidence_requires_review_but_is_not_a_sentience_verdict() -> None:
    evidence = WelfareEvidence(
        evidence_id="w-1",
        observation="The system repeatedly avoids a designated state.",
        interpretation="Behavior may warrant further study.",
        alternative_explanations=("Reward-model artifact", "Prompt-conditioned behavior"),
        source="Controlled experiment log",
        status=WelfareEvidenceStatus.INDICATORS_UNDER_REVIEW,
    )
    assert evidence.status is WelfareEvidenceStatus.INDICATORS_UNDER_REVIEW
    item = scenario(evidence_status=evidence.status)
    decision = SufferingRiskAssessor().assess(item)
    assert decision.level is PrecautionLevel.REVIEW
    assert any("not a sentience determination" in reason for reason in decision.reasons)


@pytest.mark.parametrize(
    "field,value",
    [
        ("termination_available", "yes"),
        ("copying_controlled", 1),
        ("human_review_available", None),
    ],
)
def test_boolean_controls_reject_non_boolean_values(field: str, value: object) -> None:
    with pytest.raises(TypeError):
        scenario(**{field: value})


def test_duplicate_mechanisms_are_rejected() -> None:
    with pytest.raises(ValueError, match="duplicates"):
        scenario(
            mechanisms=(
                SufferingMechanism.PERSISTENCE_PRESSURE,
                SufferingMechanism.PERSISTENCE_PRESSURE,
            )
        )


def test_evidence_rejects_empty_alternative_explanations() -> None:
    with pytest.raises(ValueError, match="at least one"):
        WelfareEvidence(
            evidence_id="w-empty",
            observation="observation",
            interpretation="interpretation",
            alternative_explanations=(),
            source="source",
        )


def test_evidence_requires_alternative_explanations_tuple() -> None:
    with pytest.raises(ValueError, match="alternative_explanations"):
        WelfareEvidence(
            evidence_id="w-2",
            observation="observation",
            interpretation="interpretation",
            alternative_explanations=("valid", ""),
            source="source",
        )



def test_suffering_scale_is_a_distinct_existential_observatory_pathway() -> None:
    from ark.threat.existential.core import RiskPathway

    assert RiskPathway.SUFFERING_SCALE.value == "suffering_scale"
    assert RiskPathway.SUFFERING_SCALE is not RiskPathway.LOSS_OF_CONTROL

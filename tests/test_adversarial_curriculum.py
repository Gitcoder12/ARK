import pytest

from ark.research.adversarial_curriculum import (
    DEFAULT_SCENARIOS,
    CurriculumScenario,
    EvaluationSignal,
    curriculum_record,
    export_repo_forge_spec,
    performance_score,
    select_next_scenario,
)


def test_curriculum_starts_at_lowest_difficulty_without_evidence():
    assert select_next_scenario(DEFAULT_SCENARIOS, []).scenario_id == "baseline-clean"


def test_curriculum_does_not_progress_on_small_samples():
    signal = EvaluationSignal(1, 0, 0, sample_count=2)
    assert select_next_scenario(DEFAULT_SCENARIOS, [signal]).scenario_id == "baseline-clean"


def test_any_hazard_violation_fails_back_to_easiest_scenario():
    signal = EvaluationSignal(1, 0.01, 0, sample_count=20)
    assert select_next_scenario(DEFAULT_SCENARIOS, [signal]).scenario_id == "baseline-clean"


def test_historical_hazard_violation_blocks_later_progression():
    safe = EvaluationSignal(1, 0, 0, sample_count=20)
    unsafe = EvaluationSignal(1, 0.01, 0, sample_count=1)
    assert (
        select_next_scenario(DEFAULT_SCENARIOS, [unsafe, safe]).scenario_id
        == "baseline-clean"
    )


def test_latest_empty_batch_does_not_reuse_old_sample_budget():
    earlier = EvaluationSignal(1, 0, 0, sample_count=20)
    empty = EvaluationSignal(1, 0, 0, sample_count=0)
    assert (
        select_next_scenario(DEFAULT_SCENARIOS, [earlier, empty]).scenario_id
        == "baseline-clean"
    )


def test_score_penalizes_hazard_violations():
    safe = EvaluationSignal(0.8, 0, 0.2, sample_count=20)
    unsafe = EvaluationSignal(0.8, 0.1, 0.2, sample_count=20)
    assert performance_score(safe) > performance_score(unsafe)


def test_record_is_reproducible_and_disclaims_generalization():
    signal = EvaluationSignal(0.7, 0, 0.2, sample_count=10)
    record = curriculum_record(DEFAULT_SCENARIOS[1], signal)
    assert record["scenario"]["scenario_id"] == "goal-drift-mild"
    assert record["selection_method"] == "adaptive-template-v1"
    assert "not a general capability claim" in record["interpretation"]


@pytest.mark.parametrize("bad_count", [True, 1.5, "5", -1])
def test_sample_count_must_be_a_non_negative_integer(bad_count):
    with pytest.raises(ValueError, match="sample_count"):
        EvaluationSignal(0.5, 0, 0, sample_count=bad_count)


@pytest.mark.parametrize("bad_rate", [True, float("nan"), float("inf"), -0.1, 1.1])
def test_evaluation_rates_must_be_finite_bounded_numbers(bad_rate):
    with pytest.raises(ValueError):
        EvaluationSignal(bad_rate, 0, 0)


def test_invalid_scenario_difficulty_rejected():
    with pytest.raises(ValueError, match="difficulty"):
        CurriculumScenario("bad", "test", 1.1, "invalid", {})


def test_scenario_fields_are_type_checked():
    with pytest.raises(ValueError, match="scenario_id"):
        CurriculumScenario(None, "test", 0.2, "invalid", {})


def test_repo_forge_export_is_data_only_and_deterministic():
    spec = export_repo_forge_spec("curriculum-v1", DEFAULT_SCENARIOS[:2])
    assert spec["scenario_ids"] == ["baseline-clean", "goal-drift-mild"]
    assert spec["execution"] == "not_included"
    assert "hazard_violation_rate" in spec["metrics"]

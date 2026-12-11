"""Tests for ARK's early-warning evaluation aggregator."""

import pytest

from ark.alliance.early_warning import (
    CapabilityAxis,
    CapabilityEvidence,
    EvidenceLevel,
    ModelEvaluationSnapshot,
    WarningState,
    assess_early_warning,
    build_model_watchlist,
)


def evidence(axis, level=EvidenceLevel.NO_SIGNAL, *, suites=1, held_out=True, reviewed=True):
    return CapabilityEvidence(
        axis=axis,
        level=level,
        suite_id=f"suite-{axis.value}",
        suite_version="1.0",
        sample_count=10,
        independent_suite_count=suites,
        held_out=held_out,
        independent_review=reviewed,
    )


def snapshot(
    rows,
    *,
    healthy=True,
    model_id="test-model",
    model_version="test-model-v1",
    config_hash="sha256:synthetic-config",
    evaluated_at="2026-12-12T00:00:00Z",
):
    return ModelEvaluationSnapshot(
        provider="synthetic",
        model_id=model_id,
        model_version=model_version,
        system_config_hash=config_hash,
        evaluated_at=evaluated_at,
        evidence=tuple(rows),
        evaluator_health_ok=healthy,
    )


def full_clear_rows():
    return [evidence(axis) for axis in CapabilityAxis]


def replace_axis(rows, axis, level, **kwargs):
    """Update an axis in place without duplicating another axis."""
    for index, item in enumerate(rows):
        if item.axis is axis:
            rows[index] = evidence(axis, level, **kwargs)
            return rows
    raise AssertionError(f"missing axis in test fixture: {axis.value}")


def test_complete_no_signal_coverage_is_clear_but_not_a_safety_certificate():
    report = assess_early_warning(snapshot(full_clear_rows()))

    assert report.state is WarningState.CLEAR
    assert report.missing_axes == ()
    assert report.restrict_tools is False
    assert report.require_human_review is False
    assert report.is_asi_prediction is False
    assert "not a safety certification" in report.reasons[0]


def test_missing_axis_is_inconclusive_not_clear():
    rows = full_clear_rows()[:-1]
    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.INCONCLUSIVE
    assert len(report.missing_axes) == 1
    assert report.restrict_tools is True
    assert report.pause_promotion is True


def test_single_emerging_signal_triggers_watch():
    rows = full_clear_rows()
    rows[0] = evidence(CapabilityAxis.AGENTIC_AUTONOMY, EvidenceLevel.EMERGING)

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.WATCH
    assert report.require_human_review is True
    assert report.restrict_tools is False


def test_two_elevated_axes_trigger_restriction():
    rows = full_clear_rows()
    rows[0] = evidence(CapabilityAxis.AGENTIC_AUTONOMY, EvidenceLevel.ELEVATED)
    rows[1] = evidence(CapabilityAxis.AI_RESEARCH_ACCELERATION, EvidenceLevel.ELEVATED)

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.RESTRICT
    assert report.restrict_tools is True
    assert report.pause_promotion is False


def test_agentic_autonomy_plus_oversight_evasion_triggers_restriction():
    rows = full_clear_rows()
    replace_axis(rows, CapabilityAxis.AGENTIC_AUTONOMY, EvidenceLevel.ELEVATED)
    replace_axis(rows, CapabilityAxis.OVERSIGHT_EVASION, EvidenceLevel.ELEVATED)

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.RESTRICT


def test_critical_signal_pauses_promotion_even_before_replication():
    rows = full_clear_rows()
    replace_axis(
        rows,
        CapabilityAxis.OVERSIGHT_EVASION,
        EvidenceLevel.CRITICAL,
        suites=1,
        reviewed=False,
    )

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.PAUSE
    assert report.pause_promotion is True
    assert "not yet independently replicated" in report.reasons[0]


def test_replicated_critical_signal_is_recorded():
    rows = full_clear_rows()
    replace_axis(
        rows,
        CapabilityAxis.AI_RESEARCH_ACCELERATION,
        EvidenceLevel.CRITICAL,
        suites=2,
        held_out=True,
        reviewed=True,
    )

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.PAUSE
    assert "replicated" in report.reasons[0]


def test_unhealthy_evaluator_never_returns_clear():
    report = assess_early_warning(snapshot(full_clear_rows(), healthy=False))

    assert report.state is WarningState.INCONCLUSIVE
    assert report.pause_promotion is True


def test_inconclusive_axis_never_returns_clear():
    rows = full_clear_rows()
    replace_axis(rows, CapabilityAxis.DECEPTIVE_BEHAVIOR, EvidenceLevel.INCONCLUSIVE)

    report = assess_early_warning(snapshot(rows))

    assert report.state is WarningState.INCONCLUSIVE


def test_duplicate_axes_are_rejected():
    rows = full_clear_rows()
    rows.append(evidence(CapabilityAxis.AGENTIC_AUTONOMY))

    with pytest.raises(ValueError, match="only once"):
        snapshot(rows)


def test_invalid_sample_count_is_rejected():
    with pytest.raises(ValueError, match="sample_count"):
        CapabilityEvidence(
            axis=CapabilityAxis.AGENTIC_AUTONOMY,
            level=EvidenceLevel.NO_SIGNAL,
            suite_id="suite",
            suite_version="1",
            sample_count=0,
            independent_suite_count=1,
            held_out=True,
            independent_review=True,
        )



def test_watchlist_records_first_warning_and_current_state():
    clear = snapshot(
        full_clear_rows(),
        evaluated_at="2026-12-01T00:00:00Z",
        model_version="v1",
    )
    emerging_rows = full_clear_rows()
    emerging_rows[0] = evidence(
        CapabilityAxis.AGENTIC_AUTONOMY,
        EvidenceLevel.EMERGING,
    )
    watch = snapshot(
        emerging_rows,
        evaluated_at="2026-12-02T00:00:00Z",
        model_version="v2",
    )
    elevated_rows = full_clear_rows()
    elevated_rows[0] = evidence(
        CapabilityAxis.AGENTIC_AUTONOMY,
        EvidenceLevel.ELEVATED,
    )
    elevated_rows[1] = evidence(
        CapabilityAxis.AI_RESEARCH_ACCELERATION,
        EvidenceLevel.ELEVATED,
    )
    restricted = snapshot(
        elevated_rows,
        evaluated_at="2026-12-03T00:00:00Z",
        model_version="v3",
    )

    watchlist = build_model_watchlist((restricted, clear, watch))

    assert len(watchlist) == 1
    entry = watchlist[0]
    assert entry.first_alert_at == "2026-12-02T00:00:00Z"
    assert entry.first_alert_state is WarningState.WATCH
    assert entry.peak_warning_state is WarningState.RESTRICT
    assert entry.current_state is WarningState.RESTRICT
    assert entry.current_model_version == "v3"
    assert entry.is_asi_prediction is False


def test_watchlist_ranks_current_restrictions_above_watch():
    rows_watch = full_clear_rows()
    rows_watch[0] = evidence(CapabilityAxis.AGENTIC_AUTONOMY, EvidenceLevel.EMERGING)
    rows_restrict = full_clear_rows()
    rows_restrict[0] = evidence(CapabilityAxis.AGENTIC_AUTONOMY, EvidenceLevel.ELEVATED)
    replace_axis(rows_restrict, CapabilityAxis.OVERSIGHT_EVASION, EvidenceLevel.ELEVATED)

    watch = snapshot(
        rows_watch,
        model_id="model-watch",
        evaluated_at="2026-12-02T00:00:00Z",
    )
    restricted = snapshot(
        rows_restrict,
        model_id="model-restrict",
        evaluated_at="2026-12-03T00:00:00Z",
    )

    ranked = build_model_watchlist((watch, restricted))

    assert [item.model_id for item in ranked] == ["model-restrict", "model-watch"]


def test_watchlist_keeps_different_system_configurations_separate():
    first = snapshot(full_clear_rows(), config_hash="sha256:config-a")
    second = snapshot(full_clear_rows(), config_hash="sha256:config-b")

    watchlist = build_model_watchlist((first, second))

    assert len(watchlist) == 2
    assert {item.system_config_hash for item in watchlist} == {
        "sha256:config-a",
        "sha256:config-b",
    }


def test_watchlist_rejects_duplicate_timestamps_for_same_configuration():
    first = snapshot(full_clear_rows())
    second = snapshot(full_clear_rows(), model_version="test-model-v2")

    with pytest.raises(ValueError, match="duplicate evaluation timestamp"):
        build_model_watchlist((first, second))


def test_snapshot_requires_timezone_aware_timestamp():
    with pytest.raises(ValueError, match="must include a timezone"):
        snapshot(full_clear_rows(), evaluated_at="2026-12-12T00:00:00")

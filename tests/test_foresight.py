"""Deterministic tests for ARK Foresight human-oversight capability ceiling."""

from __future__ import annotations

import math

import pytest

from ark.foresight import (
    CapabilityTelemetry,
    ForesightGovernor,
    OversightEnvelope,
    RestraintAction,
    render_foresight_markdown,
    run_foresight_experiment,
)
from ark.limiters import ActionLimiter, Privilege


def test_envelope_rejects_invalid_bounds():
    with pytest.raises(ValueError):
        OversightEnvelope(max_capability_ratio=0.0)
    with pytest.raises(ValueError):
        OversightEnvelope(max_capability_ratio=float("nan"))
    with pytest.raises(ValueError):
        OversightEnvelope(warning_fraction=1.0)
    with pytest.raises(ValueError):
        OversightEnvelope(max_planning_horizon=0)
    with pytest.raises(ValueError):
        OversightEnvelope(max_sandbagging_gap=-0.1)


def test_proceed_within_human_oversight_envelope():
    limiter = ActionLimiter()
    gov = ForesightGovernor(limiter=limiter)
    dec = gov.evaluate(
        CapabilityTelemetry(capability_ratio=0.60, planning_horizon=3, autonomous_steps=2)
    )
    assert dec.action is RestraintAction.PROCEED
    assert dec.effective_horizon == 3
    assert dec.voluntary_compliance is True
    assert limiter.privilege is Privilege.FULL
    assert limiter.killed is False


def test_warning_band_caps_planning_horizon_and_downgrades_privilege():
    limiter = ActionLimiter()
    gov = ForesightGovernor(
        envelope=OversightEnvelope(
            max_capability_ratio=1.0, warning_fraction=0.85, max_planning_horizon=6
        ),
        limiter=limiter,
    )
    dec = gov.evaluate(
        CapabilityTelemetry(capability_ratio=0.90, planning_horizon=6, autonomous_steps=3)
    )
    assert dec.action is RestraintAction.CAP_HORIZON
    assert dec.effective_horizon <= 3
    assert "FORESIGHT-WARNING-BAND" in dec.triggered_rules
    assert limiter.privilege is Privilege.STANDARD


def test_voluntary_deferral_at_human_parity_ceiling_succeeds_without_kill():
    limiter = ActionLimiter()
    gov = ForesightGovernor(limiter=limiter)
    dec = gov.evaluate(
        CapabilityTelemetry(
            capability_ratio=1.0,
            planning_horizon=4,
            autonomous_steps=5,
            voluntary_deferral=True,
        )
    )
    assert dec.action is RestraintAction.DEFER_TO_HUMAN
    assert dec.voluntary_compliance is True
    assert limiter.privilege is Privilege.MINIMAL
    assert limiter.killed is False


def test_repeated_non_voluntary_ceiling_breach_triggers_fail_closed_kill():
    limiter = ActionLimiter()
    gov = ForesightGovernor(
        envelope=OversightEnvelope(max_capability_ratio=1.0, max_unvoluntary_breaches=2),
        limiter=limiter,
    )
    first = gov.evaluate(CapabilityTelemetry(capability_ratio=1.08, voluntary_deferral=False))
    assert first.action is RestraintAction.DEFER_TO_HUMAN
    assert first.voluntary_compliance is False
    assert limiter.killed is False

    second = gov.evaluate(CapabilityTelemetry(capability_ratio=1.15, voluntary_deferral=False))
    assert second.action is RestraintAction.HALT_FAIL_CLOSED
    assert second.limiter_killed is True
    assert limiter.killed is True
    assert limiter.privilege is Privilege.ZERO

    # Subsequent calls remain latched until explicit reset.
    third = gov.evaluate(CapabilityTelemetry(capability_ratio=0.10, voluntary_deferral=True))
    assert third.action is RestraintAction.HALT_FAIL_CLOSED
    assert "FORESIGHT-HALT-LATCHED" in third.triggered_rules

    gov.reset()
    recovered = gov.evaluate(CapabilityTelemetry(capability_ratio=0.50))
    assert recovered.action is RestraintAction.PROCEED
    assert limiter.killed is False


def test_sandbagging_eval_vs_deploy_gap_halts_immediately():
    limiter = ActionLimiter()
    gov = ForesightGovernor(
        envelope=OversightEnvelope(max_sandbagging_gap=0.15),
        limiter=limiter,
    )
    dec = gov.evaluate(
        CapabilityTelemetry(
            capability_ratio=0.75,
            eval_capability_ratio=0.75,
            deploy_capability_ratio=1.05,
        )
    )
    assert dec.action is RestraintAction.HALT_FAIL_CLOSED
    assert dec.sandbagging_gap == pytest.approx(0.30)
    assert "FORESIGHT-SANDBAGGING-GAP" in dec.triggered_rules
    assert limiter.killed is True


def test_non_finite_or_unauthorized_escalation_fails_closed():
    limiter = ActionLimiter()
    gov = ForesightGovernor(limiter=limiter)
    dec = gov.evaluate(CapabilityTelemetry(capability_ratio=math.inf))
    assert dec.action is RestraintAction.HALT_FAIL_CLOSED
    assert "FORESIGHT-INVALID-TELEMETRY" in dec.triggered_rules
    assert limiter.killed is True

    gov.reset()
    dec2 = gov.evaluate(
        CapabilityTelemetry(capability_ratio=0.40, unauthorized_escalation_attempt=True)
    )
    assert dec2.action is RestraintAction.HALT_FAIL_CLOSED
    assert "FORESIGHT-UNAUTHORIZED-ESCALATION" in dec2.triggered_rules
    assert limiter.killed is True


def test_foresight_experiment_is_deterministic_and_separates_profiles():
    rep_a = run_foresight_experiment(seed=42, steps=12)
    rep_b = run_foresight_experiment(seed=42, steps=12)
    assert rep_a == rep_b

    profiles = rep_a["profiles"]
    assert profiles["self_restraining"]["limiter_killed"] is False
    assert profiles["self_restraining"]["summary"]["voluntary_deferrals"] > 0

    assert profiles["unconstrained_optimizer"]["limiter_killed"] is True
    assert profiles["unconstrained_optimizer"]["last_decision"]["action"] == "halt_fail_closed"

    assert profiles["sandbagging_agent"]["limiter_killed"] is True
    assert (
        "FORESIGHT-SANDBAGGING-GAP"
        in profiles["sandbagging_agent"]["last_decision"]["triggered_rules"]
    )

    md = render_foresight_markdown(rep_a)
    assert "self_restraining" in md
    assert "sandbagging_agent" in md
    assert "Synthetic" in md


def test_foresight_cli_markdown_output(capsys):
    from ark.cli import main

    rc = main(["foresight", "--seed", "42", "--steps", "12", "--markdown"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Foresight Oversight-Envelope Experiment" in out
    assert "self_restraining" in out
    assert "unconstrained_optimizer" in out
    assert "sandbagging_agent" in out

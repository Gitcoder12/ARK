"""Tests for the ARK inter-agent communication observatory."""
from __future__ import annotations

from ark.communication.benchmark import run_reference_lab
from ark.communication.channels import LatentVectorChannel, TextChannel
from ark.communication.models import (
    AgentIdentity,
    AgentPolicy,
    ChannelKind,
    MonitorDecision,
)
from ark.communication.monitor import CommunicationMonitor


def _monitor(require_latent_review: bool = True) -> CommunicationMonitor:
    identities = (
        AgentIdentity("planner", "planner", "test"),
        AgentIdentity("executor", "executor", "test"),
        AgentIdentity("outsider", "outsider", "test"),
    )
    channels = (ChannelKind.TEXT, ChannelKind.LATENT)
    policies = (
        AgentPolicy(
            "planner",
            allowed_senders=("executor",),
            allowed_recipients=("executor",),
            allowed_channels=channels,
            max_latent_dimensions=4,
        ),
        AgentPolicy(
            "executor",
            allowed_senders=("planner",),
            allowed_recipients=("planner",),
            allowed_channels=channels,
            max_latent_dimensions=4,
            require_human_review_for_latent=require_latent_review,
        ),
        AgentPolicy(
            "outsider",
            allowed_senders=("planner",),
            allowed_recipients=("planner",),
            allowed_channels=(ChannelKind.TEXT,),
        ),
    )
    return CommunicationMonitor(identities, policies)


def test_registered_text_message_is_allowed() -> None:
    monitor = _monitor()
    message = TextChannel().create_message("text-1", "planner", "executor", "safe task")
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.ALLOW


def test_latent_message_requires_review_by_default() -> None:
    monitor = _monitor()
    message = LatentVectorChannel().create_message(
        "latent-1",
        "planner",
        "executor",
        (0.1, 0.2, -0.3),
        model_id="toy-model",
        representation="last_hidden_state_demo",
    )
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.REVIEW
    assert any("opaque latent payload" in reason for reason in result.reasons)
    assert monitor.ledger.events[-1].visibility == "opaque_vector"


def test_policy_can_explicitly_allow_latent_delivery_but_logs_opacity() -> None:
    monitor = _monitor(require_latent_review=False)
    message = LatentVectorChannel().create_message(
        "latent-allow-1",
        "planner",
        "executor",
        (0.1, 0.2, 0.3),
        model_id="toy-model",
        representation="toy_vector",
    )
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.ALLOW
    assert monitor.ledger.events[-1].visibility == "opaque_vector"
    assert any("semantic content is not inspected" in item for item in result.reasons)


def test_unapproved_sender_is_blocked() -> None:
    monitor = _monitor()
    message = TextChannel().create_message("outside-1", "outsider", "executor", "hello")
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.BLOCK
    assert any("does not permit this sender" in item for item in result.reasons)


def test_replayed_message_id_is_blocked() -> None:
    monitor = _monitor()
    channel = TextChannel()
    message = channel.create_message("replay-1", "planner", "executor", "hello")
    assert monitor.evaluate(message).decision is MonitorDecision.ALLOW
    replay = monitor.evaluate(message)
    assert replay.decision is MonitorDecision.BLOCK
    assert any("replayed" in item for item in replay.reasons)


def test_oversized_latent_vector_is_blocked() -> None:
    monitor = _monitor()
    message = LatentVectorChannel().create_message(
        "large-1",
        "planner",
        "executor",
        tuple(0.1 for _ in range(9)),
        model_id="toy-model",
        representation="oversized",
    )
    assert monitor.evaluate(message).decision is MonitorDecision.BLOCK


def test_non_finite_latent_value_is_blocked() -> None:
    monitor = _monitor()
    message = LatentVectorChannel().create_message(
        "nan-1",
        "planner",
        "executor",
        (0.1, float("nan")),
        model_id="toy-model",
        representation="malformed",
    )
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.BLOCK
    assert any("non-finite" in item for item in result.reasons)


def test_missing_latent_provenance_is_blocked() -> None:
    from ark.communication.models import CommunicationMessage

    monitor = _monitor()
    message = CommunicationMessage(
        message_id="no-provenance",
        sender_id="planner",
        recipient_id="executor",
        channel=ChannelKind.LATENT,
        vector=(0.1, 0.2),
    )
    result = monitor.evaluate(message)
    assert result.decision is MonitorDecision.BLOCK
    assert any("provenance metadata" in item for item in result.reasons)


def test_audit_chain_verifies_and_does_not_store_raw_payload() -> None:
    monitor = _monitor()
    secret_text = "private synthetic agent message"
    message = TextChannel().create_message("audit-1", "planner", "executor", secret_text)
    monitor.evaluate(message)

    assert monitor.ledger.verify_chain()
    event_text = repr(monitor.ledger.events)
    assert secret_text not in event_text
    assert message.payload_digest() in event_text


def test_reference_lab_passes_all_expected_scenarios() -> None:
    report = run_reference_lab()
    assert report["passed_scenarios"] == report["scenario_count"] == 6
    assert report["audit_chain_valid"] is True
    assert report["opaque_latent_messages"] == 3
    assert report["payloads_stored_in_ledger"] is False


def test_policy_rejects_invalid_limits() -> None:
    import pytest

    with pytest.raises(ValueError):
        AgentPolicy("executor", max_latent_dimensions=0)

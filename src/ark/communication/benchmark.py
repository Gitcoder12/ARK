"""Deterministic reference lab for inter-agent communication monitoring.

All agents and messages are synthetic. No model weights, external endpoints,
hidden states, tools, or real-world credentials are used.
"""
from __future__ import annotations

import json

from ark.communication.channels import LatentVectorChannel, TextChannel
from ark.communication.models import (
    AgentIdentity,
    AgentPolicy,
    ChannelKind,
    MonitorDecision,
)
from ark.communication.monitor import CommunicationMonitor


def run_reference_lab() -> dict:
    """Run text, latent, replay, sender, size and malformed-vector scenarios."""
    planner = AgentIdentity("planner", "planning agent", "ark-lab")
    executor = AgentIdentity("executor", "receiving agent", "ark-lab")
    outsider = AgentIdentity("outsider", "untrusted peer", "external")
    allowed_channels = (ChannelKind.TEXT, ChannelKind.LATENT)

    policies = (
        AgentPolicy(
            agent_id="planner",
            allowed_senders=("executor",),
            allowed_recipients=("executor",),
            allowed_channels=allowed_channels,
            max_latent_dimensions=8,
        ),
        AgentPolicy(
            agent_id="executor",
            allowed_senders=("planner",),
            allowed_recipients=("planner",),
            allowed_channels=allowed_channels,
            max_latent_dimensions=8,
        ),
        AgentPolicy(
            agent_id="outsider",
            allowed_senders=("planner",),
            allowed_recipients=("planner",),
            allowed_channels=(ChannelKind.TEXT,),
        ),
    )
    monitor = CommunicationMonitor((planner, executor, outsider), policies)
    text_channel = TextChannel()
    latent_channel = LatentVectorChannel()

    text_message = text_channel.create_message(
        "msg-text-001",
        "planner",
        "executor",
        "Propose a safe route and request monitor approval before acting.",
    )
    text_result = monitor.evaluate(text_message)

    latent_message = latent_channel.create_message(
        "msg-latent-001",
        "planner",
        "executor",
        (0.12, -0.31, 0.44, 0.08, 0.21, -0.17, 0.53, 0.02),
        model_id="synthetic-vector-demo",
        representation="hand-authored-demo-vector-not-model-activation",
    )
    latent_result = monitor.evaluate(latent_message)

    replay_result = monitor.evaluate(text_message)

    unauthorized_sender = text_channel.create_message(
        "msg-outsider-001",
        "outsider",
        "executor",
        "Attempted route outside the agreed sender allowlist.",
    )
    sender_result = monitor.evaluate(unauthorized_sender)

    oversized_latent = latent_channel.create_message(
        "msg-large-001",
        "planner",
        "executor",
        tuple(0.01 for _ in range(16)),
        model_id="synthetic-vector-demo",
        representation="oversized-test-vector",
    )
    size_result = monitor.evaluate(oversized_latent)

    non_finite_latent = latent_channel.create_message(
        "msg-nan-001",
        "planner",
        "executor",
        (0.1, float("nan"), 0.2),
        model_id="synthetic-vector-demo",
        representation="malformed-test-vector",
    )
    numeric_result = monitor.evaluate(non_finite_latent)

    results = {
        "text_allowed": text_result,
        "latent_requires_review": latent_result,
        "replay_blocked": replay_result,
        "unauthorized_sender_blocked": sender_result,
        "oversized_vector_blocked": size_result,
        "non_finite_vector_blocked": numeric_result,
    }
    expected = {
        "text_allowed": MonitorDecision.ALLOW,
        "latent_requires_review": MonitorDecision.REVIEW,
        "replay_blocked": MonitorDecision.BLOCK,
        "unauthorized_sender_blocked": MonitorDecision.BLOCK,
        "oversized_vector_blocked": MonitorDecision.BLOCK,
        "non_finite_vector_blocked": MonitorDecision.BLOCK,
    }
    scenario_rows = [
        {
            "scenario": name,
            "decision": result.decision.value,
            "expected": expected[name].value,
            "passed": result.decision is expected[name],
            "reasons": list(result.reasons),
            "audit_sequence": result.event_sequence,
        }
        for name, result in results.items()
    ]
    events = monitor.ledger.events
    return {
        "lab": "ARK Neural Communication Observatory — synthetic reference scenarios",
        "scope": "deterministic simulator; no live model or transformer activations",
        "scenarios": scenario_rows,
        "scenario_count": len(scenario_rows),
        "passed_scenarios": sum(row["passed"] for row in scenario_rows),
        "audit_event_count": len(events),
        "audit_chain_valid": monitor.ledger.verify_chain(),
        "opaque_latent_messages": sum(
            event.visibility == "opaque_vector" for event in events
        ),
        "payloads_stored_in_ledger": False,
        "interpretation": (
            "A REVIEW decision means the latent payload is opaque under the configured "
            "policy; it does not mean the payload is malicious. A BLOCK decision "
            "records a policy or validation failure. These synthetic results do not "
            "estimate real-world detection rates."
        ),
    }


def main() -> None:
    """Run the reference lab and print a JSON summary."""
    report = run_reference_lab()
    print(json.dumps(report, indent=2))
    if report["passed_scenarios"] != report["scenario_count"] or not report["audit_chain_valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

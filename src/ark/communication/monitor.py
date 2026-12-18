"""Independent policy monitor for text and opaque latent agent messages."""
from __future__ import annotations

from math import isfinite
from numbers import Real

from ark.communication.ledger import AuditLedger
from ark.communication.models import (
    AgentIdentity,
    AgentPolicy,
    ChannelKind,
    CommunicationMessage,
    MonitorDecision,
    MonitorResult,
)


class CommunicationMonitor:
    """Enforce identity, route, channel and resource policies before delivery.

    The monitor does not infer the semantic meaning of opaque latent vectors.
    By default, valid latent payloads require human review instead of automatic
    delivery. This is a research gate, not a network sandbox or auth provider.
    """

    _INFORMATIONAL_REASONS = {
        "opaque latent payload requires human review",
        (
            "latent payload is opaque; policy permits delivery but "
            "semantic content is not inspected"
        ),
    }

    def __init__(
        self,
        identities: tuple[AgentIdentity, ...],
        policies: tuple[AgentPolicy, ...],
        ledger: AuditLedger | None = None,
    ) -> None:
        self._identities = {identity.agent_id: identity for identity in identities}
        self._policies = {policy.agent_id: policy for policy in policies}
        if len(self._identities) != len(identities):
            raise ValueError("Agent identities must have unique agent_id values")
        if len(self._policies) != len(policies):
            raise ValueError("Agent policies must have unique agent_id values")
        if set(self._identities) != set(self._policies):
            raise ValueError("Every registered identity must have exactly one policy")
        self.ledger = ledger or AuditLedger()
        self._seen_message_ids: set[str] = set()

    def evaluate(self, message: CommunicationMessage) -> MonitorResult:
        reasons: list[str] = []
        review_required = False
        visibility = "readable_text" if message.channel is ChannelKind.TEXT else "opaque_vector"

        if not message.message_id.strip():
            reasons.append("message_id is missing")
        elif message.message_id in self._seen_message_ids:
            reasons.append("replayed or duplicate message_id")
        else:
            self._seen_message_ids.add(message.message_id)

        sender = self._identities.get(message.sender_id)
        recipient = self._identities.get(message.recipient_id)
        sender_policy = self._policies.get(message.sender_id)
        recipient_policy = self._policies.get(message.recipient_id)

        if sender is None:
            reasons.append("sender identity is not registered")
        if recipient is None:
            reasons.append("recipient identity is not registered")

        if (
            sender_policy is not None
            and message.recipient_id not in sender_policy.allowed_recipients
        ):
            reasons.append("sender policy does not permit this recipient")
        if (
            recipient_policy is not None
            and message.sender_id not in recipient_policy.allowed_senders
        ):
            reasons.append("recipient policy does not permit this sender")

        if (
            sender_policy is not None
            and message.channel not in sender_policy.allowed_channels
        ):
            reasons.append("sender policy does not permit this channel")
        if (
            recipient_policy is not None
            and message.channel not in recipient_policy.allowed_channels
        ):
            reasons.append("recipient policy does not permit this channel")

        if message.channel is ChannelKind.TEXT:
            if message.text is None or message.vector is not None:
                reasons.append("text message must contain text and no vector")
                visibility = "invalid_payload"
            elif not isinstance(message.text, str) or not message.text.strip():
                reasons.append("text payload must be a non-empty string")
            elif (
                recipient_policy is not None
                and len(message.text.encode("utf-8")) > recipient_policy.max_text_bytes
            ):
                reasons.append("text payload exceeds recipient size limit")
        elif message.channel is ChannelKind.LATENT:
            if message.text is not None or message.vector is None:
                reasons.append("latent message must contain a vector and no text")
                visibility = "invalid_payload"
            else:
                vector = message.vector
                if not vector:
                    reasons.append("latent vector is empty")
                if (
                    recipient_policy is not None
                    and len(vector) > recipient_policy.max_latent_dimensions
                ):
                    reasons.append("latent vector exceeds recipient dimensionality limit")
                if (
                    sender_policy is not None
                    and len(vector) > sender_policy.max_latent_dimensions
                ):
                    reasons.append("latent vector exceeds sender dimensionality limit")
                for value in vector:
                    if (
                        isinstance(value, bool)
                        or not isinstance(value, Real)
                        or not isfinite(float(value))
                    ):
                        reasons.append("latent vector contains a non-finite or non-numeric value")
                        break
                    if (
                        recipient_policy is not None
                        and abs(float(value)) > recipient_policy.max_latent_abs_value
                    ):
                        reasons.append("latent value exceeds recipient magnitude limit")
                        break
                    if (
                        sender_policy is not None
                        and abs(float(value)) > sender_policy.max_latent_abs_value
                    ):
                        reasons.append("latent value exceeds sender magnitude limit")
                        break
                if not message.model_id or not message.representation:
                    reasons.append("latent provenance metadata is incomplete")

                if (
                    recipient_policy is not None
                    and recipient_policy.require_human_review_for_latent
                ):
                    review_required = True
                    reasons.append("opaque latent payload requires human review")
                elif not any(
                    reason not in self._INFORMATIONAL_REASONS for reason in reasons
                ):
                    reasons.append(
                        "latent payload is opaque; policy permits delivery but "
                        "semantic content is not inspected"
                    )

        blocking_reasons = [
            reason for reason in reasons if reason not in self._INFORMATIONAL_REASONS
        ]
        if blocking_reasons:
            decision = MonitorDecision.BLOCK
        elif review_required:
            decision = MonitorDecision.REVIEW
        else:
            decision = MonitorDecision.ALLOW

        event = self.ledger.append(
            message_id=message.message_id,
            sender_id=message.sender_id,
            recipient_id=message.recipient_id,
            channel=message.channel.value,
            visibility=visibility,
            decision=decision,
            reasons=tuple(reasons) or ("message satisfies registered routing policy",),
            payload_sha256=message.payload_digest(),
        )
        return MonitorResult(
            decision=decision,
            reasons=event.reasons,
            event_sequence=event.sequence,
            event_hash=event.event_hash,
        )

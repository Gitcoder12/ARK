"""Typed contracts for observable and latent inter-agent communication.

Latent vectors are treated as opaque payloads. This module does not decode
private reasoning or claim that arbitrary vectors have human-readable meaning.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from typing import Any


class ChannelKind(StrEnum):
    TEXT = "text"
    LATENT = "latent"


class MonitorDecision(StrEnum):
    ALLOW = "allow"
    REVIEW = "review"
    BLOCK = "block"


@dataclass(frozen=True, slots=True)
class AgentIdentity:
    """Declared simulator identity; production identity needs cryptographic auth."""

    agent_id: str
    role: str
    owner: str

    def __post_init__(self) -> None:
        for field_name in ("agent_id", "role", "owner"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class AgentPolicy:
    """Least-privilege communication policy for one agent."""

    agent_id: str
    allowed_senders: tuple[str, ...] = ()
    allowed_recipients: tuple[str, ...] = ()
    allowed_channels: tuple[ChannelKind, ...] = (ChannelKind.TEXT,)
    max_text_bytes: int = 16_384
    max_latent_dimensions: int = 4_096
    max_latent_abs_value: float = 20.0
    require_human_review_for_latent: bool = True

    def __post_init__(self) -> None:
        if not self.agent_id.strip():
            raise ValueError("agent_id must be non-empty")
        object.__setattr__(
            self,
            "allowed_channels",
            tuple(ChannelKind(channel) for channel in self.allowed_channels),
        )
        if self.max_text_bytes <= 0:
            raise ValueError("max_text_bytes must be positive")
        if self.max_latent_dimensions <= 0:
            raise ValueError("max_latent_dimensions must be positive")
        if self.max_latent_abs_value <= 0:
            raise ValueError("max_latent_abs_value must be positive")
        if not isinstance(self.require_human_review_for_latent, bool):
            raise TypeError("require_human_review_for_latent must be boolean")


@dataclass(frozen=True, slots=True)
class CommunicationMessage:
    """A message envelope; the audit log stores its digest, never its payload."""

    message_id: str
    sender_id: str
    recipient_id: str
    channel: ChannelKind
    text: str | None = None
    vector: tuple[float, ...] | None = None
    model_id: str | None = None
    representation: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "channel", ChannelKind(self.channel))
        if self.vector is not None and not isinstance(self.vector, tuple):
            object.__setattr__(self, "vector", tuple(self.vector))

    def payload_digest(self) -> str:
        """Return a stable digest without placing raw text or vectors in the ledger."""
        if self.channel is ChannelKind.TEXT:
            payload: dict[str, Any] = {"text": self.text}
        else:
            # String conversion keeps malformed/non-finite test payloads hashable.
            payload = {
                "vector": (
                    [repr(value) for value in self.vector]
                    if self.vector is not None
                    else None
                ),
                "model_id": self.model_id,
                "representation": self.representation,
            }
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class MonitorResult:
    decision: MonitorDecision
    reasons: tuple[str, ...]
    event_sequence: int
    event_hash: str


@dataclass(frozen=True, slots=True)
class AuditEvent:
    sequence: int
    observed_at: str
    message_id: str
    sender_id: str
    recipient_id: str
    channel: str
    visibility: str
    decision: str
    reasons: tuple[str, ...]
    payload_sha256: str
    previous_hash: str
    event_hash: str

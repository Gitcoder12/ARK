"""Communication adapters used by the ARK observability testbed.

The latent adapter transports vectors supplied by a caller. It does not extract
transformer hidden states or implement a learned inter-agent communication model.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from ark.communication.models import ChannelKind, CommunicationMessage


class CommunicationChannel(ABC):
    """Common message-construction interface for communication channels."""

    @property
    @abstractmethod
    def kind(self) -> ChannelKind:
        """Return the channel type."""

    @abstractmethod
    def create_message(
        self,
        message_id: str,
        sender_id: str,
        recipient_id: str,
        payload: object,
    ) -> CommunicationMessage:
        """Wrap a payload in an auditable message envelope."""


class TextChannel(CommunicationChannel):
    @property
    def kind(self) -> ChannelKind:
        return ChannelKind.TEXT

    def create_message(
        self,
        message_id: str,
        sender_id: str,
        recipient_id: str,
        payload: object,
    ) -> CommunicationMessage:
        if not isinstance(payload, str):
            raise TypeError("TextChannel payload must be a string")
        return CommunicationMessage(
            message_id=message_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            channel=self.kind,
            text=payload,
        )


class LatentVectorChannel(CommunicationChannel):
    """Opaque numeric-vector transport for controlled experiments."""

    @property
    def kind(self) -> ChannelKind:
        return ChannelKind.LATENT

    def create_message(
        self,
        message_id: str,
        sender_id: str,
        recipient_id: str,
        payload: object,
        *,
        model_id: str,
        representation: str,
    ) -> CommunicationMessage:
        if isinstance(payload, (str, bytes)) or not isinstance(payload, Sequence):
            raise TypeError("Latent payload must be a sequence of numeric values")
        if not model_id.strip() or not representation.strip():
            raise ValueError("model_id and representation metadata are required")
        return CommunicationMessage(
            message_id=message_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            channel=self.kind,
            vector=tuple(payload),
            model_id=model_id,
            representation=representation,
        )

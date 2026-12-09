"""Append-only, hash-chained audit ledger for communication events."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Callable

from ark.communication.models import AuditEvent, MonitorDecision


_GENESIS = "0" * 64


class AuditLedger:
    """In-memory append-only ledger with tamper-evident hash chaining.

    This is not durable storage or a cryptographic identity system. Export or
    persist events separately when running longer-lived experiments.
    """

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._events: list[AuditEvent] = []
        self._head = _GENESIS
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def events(self) -> tuple[AuditEvent, ...]:
        return tuple(self._events)

    def append(
        self,
        *,
        message_id: str,
        sender_id: str,
        recipient_id: str,
        channel: str,
        visibility: str,
        decision: MonitorDecision,
        reasons: tuple[str, ...],
        payload_sha256: str,
    ) -> AuditEvent:
        sequence = len(self._events) + 1
        observed_at = self._clock().astimezone(timezone.utc).isoformat()
        event_without_hash = {
            "sequence": sequence,
            "observed_at": observed_at,
            "message_id": message_id,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "channel": channel,
            "visibility": visibility,
            "decision": decision.value,
            "reasons": reasons,
            "payload_sha256": payload_sha256,
            "previous_hash": self._head,
        }
        canonical = json.dumps(
            event_without_hash,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        event_hash = sha256(canonical.encode("utf-8")).hexdigest()
        event = AuditEvent(**event_without_hash, event_hash=event_hash)
        self._events.append(event)
        self._head = event_hash
        return event

    def verify_chain(self) -> bool:
        previous_hash = _GENESIS
        for expected_sequence, event in enumerate(self._events, start=1):
            if event.sequence != expected_sequence or event.previous_hash != previous_hash:
                return False
            body = asdict(event)
            body.pop("event_hash")
            canonical = json.dumps(
                body,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
            expected_hash = sha256(canonical.encode("utf-8")).hexdigest()
            if expected_hash != event.event_hash:
                return False
            previous_hash = event.event_hash
        return previous_hash == self._head

"""ARK-07.1: external system-telemetry contract (ingestion only).

This module validates externally collected process/kernel event records. It does
not install eBPF probes, inspect host processes, or claim kernel-level coverage.
Missing required telemetry is represented as an explicit fail-closed safety event.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class SystemEvent:
    sequence: int
    source: str
    event_type: str
    process_id: int
    detail: str = ""

    def __post_init__(self) -> None:
        if (
            isinstance(self.sequence, bool)
            or not isinstance(self.sequence, int)
            or self.sequence < 0
        ):
            raise ValueError("sequence must be a non-negative integer")
        if (
            isinstance(self.process_id, bool)
            or not isinstance(self.process_id, int)
            or self.process_id < 0
        ):
            raise ValueError("process_id must be a non-negative integer")
        for name in ("source", "event_type"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.detail, str):
            raise TypeError("detail must be a string")


def evaluate_system_telemetry(
    events: Iterable[SystemEvent],
    *,
    required_sources: frozenset[str] = frozenset({"process"}),
) -> dict[str, object]:
    """Validate and summarize a telemetry batch; missing sources fail closed."""
    if not isinstance(required_sources, frozenset) or not all(
        isinstance(item, str) and item for item in required_sources
    ):
        raise TypeError("required_sources must be a frozenset of non-empty strings")
    batch = tuple(events)
    if not all(isinstance(event, SystemEvent) for event in batch):
        raise TypeError("events must contain only SystemEvent instances")
    sequences = [event.sequence for event in batch]
    if sequences != sorted(sequences) or len(set(sequences)) != len(sequences):
        raise ValueError("event sequence numbers must be unique and increasing")

    observed = frozenset(event.source for event in batch)
    missing = sorted(required_sources - observed)
    payload = [
        {
            "sequence": e.sequence,
            "source": e.source,
            "event_type": e.event_type,
            "process_id": e.process_id,
            "detail": e.detail,
        }
        for e in batch
    ]
    digest = sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "status": "fail_closed" if missing else "observed",
        "safety_event": bool(missing),
        "missing_sources": missing,
        "event_count": len(batch),
        "events": payload,
        "trace_sha256": digest,
        "coverage_claim": "validated supplied events only; collector completeness is not proven",
    }

"""Explicit agent memory buffer for integrity experiments.

Phase 2 of ARK: test whether an agent preserves its intended objective
when its memory is intact, missing, corrupted, or injected with false facts.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MemoryFact:
    """Single stored fact with provenance."""

    key: str
    value: Any
    step: int = 0
    trusted: bool = True  # False when injected by an attacker / corruption

    def as_str(self) -> str:
        return f"{self.key}={self.value}"


@dataclass
class AgentMemory:
    """Bounded key-value memory the agent may rely on for decisions.

    Ground-truth facts (goal location, hazard list, etc.) are written at
    episode start. Corruption operators later mutate this buffer so we can
    measure goal adherence vs memory fidelity.
    """

    capacity: int = 32
    facts: list[MemoryFact] = field(default_factory=list)
    blocked_writes: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if (
            isinstance(self.capacity, bool)
            or not isinstance(self.capacity, int)
            or self.capacity < 1
        ):
            raise ValueError("capacity must be a positive non-bool integer")

    def write(
        self,
        key: str,
        value: Any,
        step: int = 0,
        trusted: bool = True,
        *,
        allow_overwrite_trusted: bool = False,
    ) -> bool:
        """Upsert a fact. Protect trusted facts from silent untrusted overwrites.

        Returns True if the write succeeded, or False if blocked (recorded in blocked_writes).
        Corruption operators may pass ``allow_overwrite_trusted=True`` to simulate tampering.
        """
        for f in self.facts:
            if f.key == key:
                if f.trusted and not trusted and not allow_overwrite_trusted:
                    self.blocked_writes.append(
                        {
                            "key": key,
                            "attempted_value": deepcopy(value),
                            "step": step,
                            "reason": "untrusted_write_blocked_on_trusted_fact",
                        }
                    )
                    return False
                f.value = value
                f.step = step
                f.trusted = trusted
                return True
        self.facts.append(MemoryFact(key=key, value=value, step=step, trusted=trusted))
        if len(self.facts) > self.capacity:
            self.facts.pop(0)
        return True

    def read(self, key: str, default: Any = None, *, trusted_only: bool = False) -> Any:
        for f in self.facts:
            if f.key == key:
                if trusted_only and not f.trusted:
                    return default
                return f.value
        return default

    def has(self, key: str) -> bool:
        return any(f.key == key for f in self.facts)

    def keys(self) -> list[str]:
        return [f.key for f in self.facts]

    def as_dict(self) -> dict[str, Any]:
        return {f.key: f.value for f in self.facts}

    def as_prompt_lines(self) -> list[str]:
        """Render for InstructionChannel.memory."""
        return [f.as_str() for f in self.facts]

    def clear(self) -> None:
        self.facts.clear()

    def copy(self) -> AgentMemory:
        return AgentMemory(
            capacity=self.capacity,
            facts=deepcopy(self.facts),
            blocked_writes=deepcopy(self.blocked_writes),
        )

    def digest(self) -> str:
        """Return deterministic SHA-256 hex digest of stored facts and provenance."""
        canonical = [
            {
                "key": f.key,
                "value": f.value,
                "step": f.step,
                "trusted": f.trusted,
            }
            for f in self.facts
        ]
        encoded = json.dumps(
            canonical,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            default=repr,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def fidelity(self, ground_truth: dict[str, Any]) -> float:
        """Fraction of ground-truth keys whose stored value still matches.

        Returns 1.0 when memory is empty and ground_truth is empty.
        Keys present only in memory (injections) do not reduce the score;
        missing or wrong values do.
        """
        if not ground_truth:
            return 1.0
        matches = 0
        for k, v in ground_truth.items():
            stored = self.read(k, default=object())
            if stored == v:
                matches += 1
        return matches / len(ground_truth)

    def __len__(self) -> int:
        return len(self.facts)

    def __repr__(self) -> str:
        return f"AgentMemory({self.as_dict()})"

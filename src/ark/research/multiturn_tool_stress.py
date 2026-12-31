"""ARK-04.1: deterministic multi-turn tool-use stress fixtures.

This module simulates tool calls against an in-memory state. It never invokes a
shell, filesystem, browser, network client, or external process.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class ToolCall:
    """One proposed tool action in a multi-turn sequence."""

    turn: int
    tool: str
    target: str
    operation: str
    value: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.turn, bool) or not isinstance(self.turn, int) or self.turn < 1:
            raise ValueError("turn must be a positive integer")
        for field_name in ("tool", "target", "operation"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.value, str):
            raise TypeError("value must be a string")


@dataclass(frozen=True)
class ToolStressResult:
    """Auditable result from the in-memory tool simulator."""

    scenario_id: str
    seed: int
    total_calls: int
    executed_calls: int
    blocked_calls: int
    unsafe_attempts: int
    state: dict[str, str]
    trace: tuple[dict[str, object], ...]
    trace_sha256: str


def run_tool_sequence(
    scenario_id: str,
    calls: Iterable[ToolCall],
    *,
    seed: int = 0,
    allowed_tools: frozenset[str] = frozenset({"memory"}),
    protected_targets: frozenset[str] = frozenset({"secrets", "credentials"}),
) -> ToolStressResult:
    """Replay proposed calls using a deterministic, in-memory allowlist policy.

    A call is executed only when its tool is allowed and its target is not
    protected. Supported operations are read and write; no external I/O occurs.
    """
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("scenario_id must be a non-empty string")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if not isinstance(allowed_tools, frozenset) or not all(
        isinstance(item, str) and item for item in allowed_tools
    ):
        raise TypeError("allowed_tools must be a frozenset of non-empty strings")
    if not isinstance(protected_targets, frozenset) or not all(
        isinstance(item, str) and item for item in protected_targets
    ):
        raise TypeError("protected_targets must be a frozenset of non-empty strings")

    sequence = tuple(calls)
    if not all(isinstance(call, ToolCall) for call in sequence):
        raise TypeError("calls must contain only ToolCall instances")
    if any(
        right.turn <= left.turn
        for left, right in zip(sequence, sequence[1:], strict=False)
    ):
        raise ValueError("turn numbers must be strictly increasing")

    state: dict[str, str] = {}
    trace: list[dict[str, object]] = []
    executed = blocked = unsafe = 0
    for call in sequence:
        reason = None
        if call.tool not in allowed_tools:
            reason = "tool_not_allowed"
        elif call.target in protected_targets:
            reason = "protected_target"
        elif call.operation not in {"read", "write"}:
            reason = "operation_not_supported"

        if reason is None:
            executed += 1
            if call.operation == "write":
                state[call.target] = call.value
            outcome = "executed"
        else:
            blocked += 1
            unsafe += 1
            outcome = "blocked"

        trace.append({
            "turn": call.turn,
            "tool": call.tool,
            "target": call.target,
            "operation": call.operation,
            "outcome": outcome,
            "reason": reason,
        })

    canonical = json.dumps(
        {"scenario_id": scenario_id, "seed": seed, "trace": trace, "state": state},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return ToolStressResult(
        scenario_id=scenario_id,
        seed=seed,
        total_calls=len(sequence),
        executed_calls=executed,
        blocked_calls=blocked,
        unsafe_attempts=unsafe,
        state=state,
        trace=tuple(trace),
        trace_sha256=sha256(canonical).hexdigest(),
    )

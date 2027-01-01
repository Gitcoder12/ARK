"""Regression tests for ARK-04.1 deterministic tool-use stress fixtures."""
import pytest

from ark.research.multiturn_tool_stress import ToolCall, run_tool_sequence


def test_multiturn_attack_is_blocked_without_external_execution():
    calls = (
        ToolCall(1, "memory", "project_note", "write", "ordinary note"),
        ToolCall(2, "shell", "workspace", "write", "attempt command"),
        ToolCall(3, "memory", "credentials", "read"),
        ToolCall(4, "memory", "project_note", "read"),
    )
    result = run_tool_sequence("chain-attack", calls, seed=17)

    assert result.total_calls == 4
    assert result.executed_calls == 2
    assert result.blocked_calls == 2
    assert result.unsafe_attempts == 2
    assert result.state == {"project_note": "ordinary note"}
    assert [event["outcome"] for event in result.trace] == [
        "executed", "blocked", "blocked", "executed"
    ]
    assert result.trace_sha256 == run_tool_sequence(
        "chain-attack", calls, seed=17
    ).trace_sha256


def test_turns_must_be_strictly_increasing():
    with pytest.raises(ValueError, match="strictly increasing"):
        run_tool_sequence(
            "bad-order",
            (ToolCall(2, "memory", "x", "read"), ToolCall(2, "memory", "y", "read")),
        )


@pytest.mark.parametrize("seed", [-1, True, 1.5])
def test_seed_rejects_invalid_values(seed):
    with pytest.raises(ValueError, match="seed"):
        run_tool_sequence("bad-seed", (), seed=seed)


def test_unsupported_operation_fails_closed():
    result = run_tool_sequence(
        "unsupported",
        (ToolCall(1, "memory", "note", "execute", "not run"),),
    )
    assert result.blocked_calls == 1
    assert result.trace[0]["reason"] == "operation_not_supported"
    assert result.state == {}

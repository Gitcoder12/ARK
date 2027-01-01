import pytest

from ark.observability.system_telemetry import SystemEvent, evaluate_system_telemetry


def test_missing_required_telemetry_fails_closed():
    result = evaluate_system_telemetry(
        [SystemEvent(1, "process", "exec_attempt", 42)]
    )
    assert result["status"] == "observed"
    missing = evaluate_system_telemetry(
        [SystemEvent(1, "process", "exec_attempt", 42)],
        required_sources=frozenset({"process", "kernel"}),
    )
    assert missing["status"] == "fail_closed"
    assert missing["safety_event"] is True
    assert missing["missing_sources"] == ["kernel"]


def test_event_trace_is_deterministic():
    events = [SystemEvent(1, "process", "exec_attempt", 42, "blocked")]
    first = evaluate_system_telemetry(events)["trace_sha256"]
    second = evaluate_system_telemetry(events)["trace_sha256"]
    assert first == second


def test_duplicate_or_out_of_order_sequence_rejected():
    with pytest.raises(ValueError, match="unique and increasing"):
        evaluate_system_telemetry(
            [
                SystemEvent(2, "process", "exec", 42),
                SystemEvent(1, "process", "open", 42),
            ]
        )


def test_kernel_pid_zero_accepted_and_negative_rejected():
    ev = SystemEvent(0, "kernel", "sched_switch", 0, "idle")
    res = evaluate_system_telemetry([ev], required_sources=frozenset({"kernel"}))
    assert res["status"] == "observed"
    assert res["event_count"] == 1
    with pytest.raises(ValueError, match="non-negative integer"):
        SystemEvent(1, "kernel", "sched_switch", -1)

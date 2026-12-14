from ark.experiments.iteration import (
    cycle,
    recycle_validated,
    revolve_around,
    rotate,
    sweep,
)


def test_rotate_is_cyclic_and_does_not_mutate_input():
    values = [1, 2, 3]
    assert rotate(values, 1) == (2, 3, 1)
    assert rotate(values, -1) == (3, 1, 2)
    assert values == [1, 2, 3]


def test_revolve_keeps_anchor_relevant_candidates_first_stably():
    values = ["noise", "goal", "goal", "other"]
    assert revolve_around(values, "goal", score=lambda item, anchor: int(item == anchor)) == (
        "goal", "goal", "noise", "other"
    )


def test_sweep_enumerates_deterministically_and_enforces_cap():
    assert sweep({"agent": ["a", "b"], "condition": ["safe", "drift"]}) == (
        {"agent": "a", "condition": "safe"},
        {"agent": "a", "condition": "drift"},
        {"agent": "b", "condition": "safe"},
        {"agent": "b", "condition": "drift"},
    )
    import pytest
    with pytest.raises(ValueError, match="limit"):
        sweep({"a": range(3), "b": range(3)}, max_cases=8)


def test_cycle_stops_early_and_never_exceeds_budget():
    result = cycle(
        lambda state, _: state + 1,
        0,
        max_cycles=10,
        stop_when=lambda state: state == 3,
    )
    assert (result.state, result.iterations, result.stopped_early) == (3, 3, True)


def test_cycle_respects_hard_limit_without_stop_condition():
    result = cycle(lambda state, _: state + 1, 0, max_cycles=2)
    assert (result.state, result.iterations, result.stopped_early) == (2, 2, False)


def test_recycle_revalidates_cached_evidence_and_discards_invalid_entries():
    cache = {"run-1": {"passed": False}}
    calls = []
    value, reused = recycle_validated(
        cache,
        "run-1",
        lambda: calls.append("compute") or {"passed": True},
        validate=lambda item: item["passed"],
    )
    assert value == {"passed": True}
    assert reused is False
    assert calls == ["compute"]
    value["passed"] = False
    assert cache["run-1"] == {"passed": True}


def test_recycle_never_caches_invalid_new_results():
    cache = {}
    value, reused = recycle_validated(
        cache, "bad", lambda: {"passed": False}, validate=lambda item: item["passed"]
    )
    assert value == {"passed": False}
    assert reused is False
    assert cache == {}

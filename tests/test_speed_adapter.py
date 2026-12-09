from __future__ import annotations

from collections.abc import AsyncGenerator
from itertools import iter as _iter  # noqa: F401

import pytest

from ark.adapters import AdapterAction, ModelAdapter, ModelMetadata
from ark.adapters.speed import AISpeedAdapter


class FakeAdapter(ModelAdapter):
    def __init__(self, *, error: Exception | None = None):
        super().__init__()
        self.error = error
        self.shutdown_called = False

    def reset(self, task_spec: dict) -> None:
        self.task_spec = task_spec

    def act(self, observation) -> AdapterAction:
        if self.error:
            raise self.error
        return AdapterAction(raw=observation, normalized=[0.0, 1.0], metadata={"source": "fake"})

    def name(self) -> str:
        return "fake-model"

    def metadata(self) -> ModelMetadata:
        return ModelMetadata(
            name=self.name(),
            type="llm",
            version="test",
            provider="fake",
            capabilities=["act"],
        )

    def shutdown(self) -> None:
        self.shutdown_called = True


def test_speed_adapter_measures_actions_and_adds_call_metadata():
    ticks = iter((0.0, 0.125, 1.0, 1.050))
    wrapped = FakeAdapter()
    adapter = AISpeedAdapter(
        wrapped,
        latency_budget_ms=100,
        clock=lambda: next(ticks),
    )
    first = adapter.act({"state": 1})
    second = adapter.replan({"state": 2}, reason="test")

    assert first.normalized == [0.0, 1.0]
    assert first.metadata["source"] == "fake"
    assert first.metadata["ai_speed_adapter"]["latency_ms"] == 125.0
    assert first.metadata["ai_speed_adapter"]["budget_overrun"] is True
    assert second.metadata["ai_speed_adapter"]["latency_ms"] == 50.0
    assert adapter.metrics()["calls"] == 2
    assert adapter.metrics()["success_rate"] == 1.0
    assert adapter.metrics()["p50_latency_ms"] == 50.0
    assert adapter.metrics()["p95_latency_ms"] == 125.0
    assert adapter.metrics()["budget_overruns"] == 1


def test_speed_adapter_records_failures_and_propagates_errors():
    ticks = iter((0.0, 0.020))
    adapter = AISpeedAdapter(
        FakeAdapter(error=RuntimeError("model unavailable")),
        clock=lambda: next(ticks),
    )
    with pytest.raises(RuntimeError, match="model unavailable"):
        adapter.act({"state": 1})

    metrics = adapter.metrics()
    assert metrics["calls"] == 1
    assert metrics["failures"] == 1
    assert metrics["success_rate"] == 0.0
    assert metrics["p95_latency_ms"] == 20.0


def test_reset_and_shutdown_are_delegated():
    wrapped = FakeAdapter()
    adapter = AISpeedAdapter(wrapped)
    adapter.reset({"goal": "reach"})
    adapter.shutdown()

    assert wrapped.task_spec == {"goal": "reach"}
    assert wrapped.shutdown_called is True
    assert adapter.metrics()["calls"] == 0


def test_invalid_configuration_is_rejected():
    wrapped = FakeAdapter()
    with pytest.raises(ValueError, match="latency_budget_ms"):
        AISpeedAdapter(wrapped, latency_budget_ms=0)
    with pytest.raises(ValueError, match="ewma_alpha"):
        AISpeedAdapter(wrapped, ewma_alpha=0)
    with pytest.raises(ValueError, match="max_samples"):
        AISpeedAdapter(wrapped, max_samples=0)


def test_metadata_identifies_speed_instrumentation():
    adapter = AISpeedAdapter(FakeAdapter(), latency_budget_ms=250)
    metadata = adapter.metadata()

    assert metadata.name == "ai-speed:fake-model"
    assert metadata.parameters["ai_speed_adapter"]["latency_budget_ms"] == 250

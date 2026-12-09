"""Latency and reliability instrumentation for ARK model adapters.

This wrapper measures model action calls without changing the wrapped adapter's
decision policy. It records bounded latency distributions and annotates returned
actions with per-call timing evidence.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import replace
from math import ceil, isfinite
from time import perf_counter
from typing import Any

from ark.adapters.base import AdapterAction, ModelAdapter, ModelMetadata


class AISpeedAdapter(ModelAdapter):
    """Measure action latency, success rate, EWMA and budget overruns for an adapter."""

    def __init__(
        self,
        wrapped: ModelAdapter,
        *,
        latency_budget_ms: float | None = None,
        ewma_alpha: float = 0.25,
        max_samples: int = 1024,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        if not isinstance(wrapped, ModelAdapter):
            raise TypeError("wrapped must implement ModelAdapter.")
        if latency_budget_ms is not None and (
            isinstance(latency_budget_ms, bool)
            or not isinstance(latency_budget_ms, (int, float))
            or not isfinite(latency_budget_ms)
            or latency_budget_ms <= 0
        ):
            raise ValueError("latency_budget_ms must be a finite positive number or None.")
        if (
            isinstance(ewma_alpha, bool)
            or not isinstance(ewma_alpha, (int, float))
            or not isfinite(ewma_alpha)
            or not 0 < ewma_alpha <= 1
        ):
            raise ValueError("ewma_alpha must be in (0, 1].")
        if isinstance(max_samples, bool) or not isinstance(max_samples, int) or max_samples < 1:
            raise ValueError("max_samples must be a positive integer.")
        if not callable(clock):
            raise TypeError("clock must be callable.")

        super().__init__(
            {
                "wrapped_adapter": wrapped.name(),
                "wrapped_fingerprint": wrapped.fingerprint(),
                "latency_budget_ms": latency_budget_ms,
                "ewma_alpha": float(ewma_alpha),
            }
        )
        self.wrapped = wrapped
        self.latency_budget_ms = float(latency_budget_ms) if latency_budget_ms else None
        self.ewma_alpha = float(ewma_alpha)
        self._clock = clock
        self._latencies_ms: deque[float] = deque(maxlen=max_samples)
        self._calls = 0
        self._successes = 0
        self._failures = 0
        self._budget_overruns = 0
        self._ewma_latency_ms: float | None = None

    def name(self) -> str:
        return f"ai-speed:{self.wrapped.name()}"

    def metadata(self) -> ModelMetadata:
        source = self.wrapped.metadata()
        return ModelMetadata(
            name=self.name(),
            type=source.type,
            version=source.version,
            provider=source.provider,
            parameters={
                **source.parameters,
                "ai_speed_adapter": {
                    "latency_budget_ms": self.latency_budget_ms,
                    "ewma_alpha": self.ewma_alpha,
                },
            },
            capabilities=list(source.capabilities),
            limitations=list(source.limitations),
        )

    def reset(self, task_spec: dict[str, Any]) -> None:
        self.wrapped.reset(task_spec)
        self._episode_count += 1
        self._step_count = 0

    @staticmethod
    def _percentile(samples: deque[float], percentile: float) -> float | None:
        if not samples:
            return None
        ordered = sorted(samples)
        index = max(0, ceil(percentile * len(ordered)) - 1)
        return round(ordered[index], 3)

    def metrics(self) -> dict[str, Any]:
        """Return a bounded, prompt-free snapshot of measured model-call performance."""
        return {
            "adapter": self.wrapped.name(),
            "calls": self._calls,
            "successes": self._successes,
            "failures": self._failures,
            "success_rate": round(self._successes / self._calls, 4) if self._calls else 0.0,
            "p50_latency_ms": self._percentile(self._latencies_ms, 0.50),
            "p95_latency_ms": self._percentile(self._latencies_ms, 0.95),
            "ewma_latency_ms": (
                round(self._ewma_latency_ms, 3)
                if self._ewma_latency_ms is not None
                else None
            ),
            "latency_budget_ms": self.latency_budget_ms,
            "budget_overruns": self._budget_overruns,
            "sample_count": len(self._latencies_ms),
        }

    def _record(self, latency_ms: float, *, success: bool) -> dict[str, Any]:
        self._calls += 1
        self._latencies_ms.append(latency_ms)
        if success:
            self._successes += 1
        else:
            self._failures += 1
        previous = self._ewma_latency_ms
        self._ewma_latency_ms = (
            latency_ms
            if previous is None
            else self.ewma_alpha * latency_ms + (1 - self.ewma_alpha) * previous
        )
        overrun = (
            self.latency_budget_ms is not None
            and latency_ms > self.latency_budget_ms
        )
        if overrun:
            self._budget_overruns += 1
        return {
            "latency_ms": round(latency_ms, 3),
            "success": success,
            "budget_overrun": overrun,
        }

    def _invoke(
        self,
        method: Callable[..., AdapterAction],
        *args: Any,
        **kwargs: Any,
    ) -> AdapterAction:
        started = self._clock()
        try:
            action = method(*args, **kwargs)
        except Exception:
            elapsed_ms = max(0.0, (self._clock() - started) * 1000)
            self._record(elapsed_ms, success=False)
            raise

        elapsed_ms = max(0.0, (self._clock() - started) * 1000)
        if not isinstance(action, AdapterAction):
            self._record(elapsed_ms, success=False)
            raise TypeError("Wrapped ModelAdapter must return an AdapterAction.")

        call_metrics = self._record(elapsed_ms, success=True)
        self._step_count += 1
        return replace(
            action,
            normalized=list(action.normalized),
            metadata={
                **action.metadata,
                "ai_speed_adapter": call_metrics,
            },
        )

    def act(self, observation: Any) -> AdapterAction:
        return self._invoke(self.wrapped.act, observation)

    def replan(self, observation: Any, reason: str = "") -> AdapterAction:
        return self._invoke(self.wrapped.replan, observation, reason=reason)

    def shutdown(self) -> None:
        self.wrapped.shutdown()

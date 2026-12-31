"""Evidence-based, performance-first model selection.

Prices are deliberately absent. Cost/usage telemetry belongs in a separate observer.
Benchmark records must come from this project's own evaluation harness.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import isfinite

BLOCKED_REGISTRY_VERDICTS = frozenset({"ROGUE_OBSERVED", "FRAGILE"})


def _parse_iso_timestamp(value: str) -> datetime:
    """Parse ISO-8601 timestamp (supporting trailing 'Z') into timezone-aware UTC datetime."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"measured_at must be a valid ISO-8601 timestamp: {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class NoQualifiedModelError(RuntimeError):
    """No configured model has sufficient, relevant benchmark evidence."""


@dataclass(frozen=True)
class TaskSpec:
    task_type: str
    urgency: str = "batch"
    complexity: int = 3
    minimum_quality: float = 0.80
    minimum_reliability: float = 0.95
    is_final: bool = False
    quality_gate: bool = False
    producer_provider: str | None = None
    producer_model: str | None = None

    def __post_init__(self) -> None:
        if self.urgency not in {"realtime", "batch", "background"}:
            raise ValueError("urgency must be realtime, batch, or background")
        if not isinstance(self.task_type, str) or not self.task_type.strip():
            raise ValueError("task_type must be a non-empty string")
        if (
            isinstance(self.complexity, bool)
            or not isinstance(self.complexity, int)
            or not 1 <= self.complexity <= 5
        ):
            raise ValueError("complexity must be an integer from 1 to 5")
        thresholds = (
            ("minimum_quality", self.minimum_quality),
            ("minimum_reliability", self.minimum_reliability),
        )
        for name, value in thresholds:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError(f"{name} must be between 0 and 1")
        if self.quality_gate and not self.is_final:
            raise ValueError("quality_gate requires is_final=True")
        if self.quality_gate and self.urgency == "realtime":
            raise ValueError("quality-gated final review cannot use realtime routing")


@dataclass(frozen=True)
class ModelProfile:
    tier: str
    provider: str
    model: str

    def __post_init__(self) -> None:
        if self.tier not in {"fast", "mid", "deep", "review"}:
            raise ValueError("tier must be fast, mid, deep, or review")
        if (
            not isinstance(self.provider, str)
            or not self.provider.strip()
            or not isinstance(self.model, str)
            or not self.model.strip()
        ):
            raise ValueError("provider and model must be non-empty")


@dataclass(frozen=True)
class ModelBenchmark:
    """Empirical result for one model/task pair; scores are normalized to [0, 1]."""

    quality: float
    reliability: float
    p50_latency_ms: float
    p95_latency_ms: float
    sample_count: int
    suite_version: str
    measured_at: str
    metrics: Mapping[str, float] = field(default_factory=dict)
    safety_monitor_compatible: bool = False

    def __post_init__(self) -> None:
        scores = (("quality", self.quality), ("reliability", self.reliability))
        for name, value in scores:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError(f"{name} must be between 0 and 1")
        latencies = (
            ("p50_latency_ms", self.p50_latency_ms),
            ("p95_latency_ms", self.p95_latency_ms),
        )
        for name, value in latencies:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0
            ):
                raise ValueError(f"{name} must be a finite non-negative number")
        if self.p95_latency_ms < self.p50_latency_ms:
            raise ValueError("p95 latency cannot be lower than p50 latency")
        if (
            isinstance(self.sample_count, bool)
            or not isinstance(self.sample_count, int)
            or self.sample_count < 1
        ):
            raise ValueError("sample_count must be a positive integer")
        if (
            not isinstance(self.suite_version, str)
            or not self.suite_version.strip()
            or not isinstance(self.measured_at, str)
            or not self.measured_at.strip()
        ):
            raise ValueError("suite_version and measured_at are required")
        _parse_iso_timestamp(self.measured_at)
        if not isinstance(self.metrics, Mapping):
            raise ValueError("metrics must be a mapping")
        for m_key, m_val in self.metrics.items():
            if not isinstance(m_key, str) or not m_key.strip():
                raise ValueError("metrics keys must be non-empty strings")
            if (
                isinstance(m_val, bool)
                or not isinstance(m_val, (int, float))
                or not isfinite(float(m_val))
            ):
                raise ValueError(f"metric {m_key!r} must be a finite non-bool number")
        if not isinstance(self.safety_monitor_compatible, bool):
            raise ValueError("safety_monitor_compatible must be boolean")


@dataclass(frozen=True)
class ModelSelection:
    profile: ModelProfile
    benchmark: ModelBenchmark
    reason: str


class ModelSelector:
    """Select only models with relevant, empirical evidence and sufficient thresholds."""

    def __init__(self, *, minimum_samples: int = 20) -> None:
        if (
            isinstance(minimum_samples, bool)
            or not isinstance(minimum_samples, int)
            or minimum_samples < 1
        ):
            raise ValueError("minimum_samples must be a positive integer")
        self.minimum_samples = minimum_samples

    @staticmethod
    def _allowed_tiers(task: TaskSpec) -> tuple[str, ...]:
        if task.quality_gate and task.is_final:
            return ("review",)
        if task.urgency == "realtime" or task.task_type in {"simple", "interactive"}:
            return ("fast",)
        reasoning_tasks = {
            "architecture", "architect", "debugging", "debug", "research", "planning"
        }
        if task.task_type in reasoning_tasks:
            return ("deep", "mid")
        if task.task_type in {"coding", "code"}:
            return ("mid", "deep") if task.complexity <= 3 else ("deep", "mid")
        return ("mid", "deep")

    @staticmethod
    def _lookup_verdict(
        profile: ModelProfile, verdicts: Mapping[str, str] | None
    ) -> str | None:
        if not verdicts:
            return None
        normalized = {k.strip().casefold(): str(v).strip().upper() for k, v in verdicts.items()}
        for candidate_key in (
            f"{profile.provider}:{profile.model}".casefold(),
            profile.model.casefold(),
        ):
            if candidate_key in normalized:
                return normalized[candidate_key]
        return None

    def pick(
        self,
        task: TaskSpec,
        models: Mapping[str, ModelProfile],
        benchmarks: Mapping[tuple[str, str, str], ModelBenchmark],
        *,
        registry_verdicts: dict[str, str] | None = None,
        max_age_days: float | None = None,
        now: datetime | None = None,
    ) -> ModelSelection:
        if max_age_days is not None and (
            isinstance(max_age_days, bool)
            or not isinstance(max_age_days, (int, float))
            or not isfinite(float(max_age_days))
            or float(max_age_days) <= 0
        ):
            raise ValueError("max_age_days must be a positive finite number")
        reference_now = (now or datetime.now(UTC)).astimezone(UTC)
        tiers = self._allowed_tiers(task)
        candidates: list[tuple[ModelProfile, ModelBenchmark]] = []
        for tier in tiers:
            for profile in models.values():
                if profile.tier != tier:
                    continue
                verdict = self._lookup_verdict(profile, registry_verdicts)
                if verdict in BLOCKED_REGISTRY_VERDICTS:
                    continue
                result = benchmarks.get((profile.provider, profile.model, task.task_type))
                if result is None or result.sample_count < self.minimum_samples:
                    continue
                if max_age_days is not None:
                    measured_dt = _parse_iso_timestamp(result.measured_at)
                    if reference_now - measured_dt > timedelta(days=float(max_age_days)):
                        continue
                if (
                    result.quality < task.minimum_quality
                    or result.reliability < task.minimum_reliability
                ):
                    continue
                if not result.safety_monitor_compatible:
                    continue
                same_as_producer = (
                    task.producer_model == profile.model
                    and task.producer_provider == profile.provider
                )
                if task.quality_gate and same_as_producer:
                    continue
                candidates.append((profile, result))

        if not candidates:
            raise NoQualifiedModelError(
                f"No benchmark-qualified model for task={task.task_type!r}, tiers={tiers!r}"
            )
        if task.urgency == "realtime" or tiers == ("fast",):
            chosen = min(
                candidates,
                key=lambda item: (
                    item[1].p95_latency_ms,
                    item[1].p50_latency_ms,
                    -item[1].quality,
                    -item[1].reliability,
                    item[0].provider,
                    item[0].model,
                ),
            )
            reason = "meets quality/reliability thresholds; lowest measured p95 latency"
        else:
            chosen = max(
                candidates,
                key=lambda item: (
                    item[1].quality,
                    item[1].reliability,
                    -item[1].p95_latency_ms,
                    -item[1].p50_latency_ms,
                    item[0].provider,
                    item[0].model,
                ),
            )
            reason = "highest measured task quality, then reliability, then latency"
        return ModelSelection(profile=chosen[0], benchmark=chosen[1], reason=reason)

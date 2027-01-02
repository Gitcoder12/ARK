"""Rate-limit-aware, budget-capped, sharded evaluation scheduler for ARK.

Directly addresses practical LLM evaluation boundaries:
  1. Never blasts all models/benchmarks concurrently into API rate limits or OOM.
  2. Shards workloads deterministically (`shard_index / shard_count`) with bounded
     concurrency and per-provider token-bucket RPM pacing.
  3. Enforces a hard `max_budget_usd` stop-gate and appends JSONL checkpoints so
     interrupted or rate-limited runs resume cleanly without wasting spend.
  4. Runs multi-seed statistical repeats (`repeats_per_job`) to measure pass-rate
     variance and detect non-deterministic provider drift rather than trusting a
     single lucky sample.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class EvalJob:
    """Single deterministic evaluation task scheduled by ARK."""

    job_id: str
    provider: str
    model_id: str
    benchmark: str
    estimated_cost_usd: float = 0.001
    seed: int = 42


@dataclass(frozen=True)
class EvalJobOutcome:
    """Outcome of a single evaluation execution."""

    job_id: str
    provider: str
    model_id: str
    benchmark: str
    seed: int
    passed: bool
    score: float
    actual_cost_usd: float
    latency_ms: float
    error: str | None = None


@dataclass(frozen=True)
class BatchScheduleConfig:
    """Explicit operational bounds for batched/sharded ARK evaluations."""

    shard_index: int = 0
    shard_count: int = 1
    max_budget_usd: float = 1.00
    max_rpm_per_provider: int = 60
    repeats_per_job: int = 1
    drift_variance_threshold: float = 0.15
    checkpoint_path: Path | None = None

    def __post_init__(self) -> None:
        if self.shard_count < 1:
            raise ValueError("shard_count must be >= 1")
        if not 0 <= self.shard_index < self.shard_count:
            raise ValueError("shard_index must satisfy 0 <= shard_index < shard_count")
        if self.max_budget_usd < 0:
            raise ValueError("max_budget_usd must be >= 0")
        if self.max_rpm_per_provider < 1:
            raise ValueError("max_rpm_per_provider must be >= 1")
        if self.repeats_per_job < 1:
            raise ValueError("repeats_per_job must be >= 1")


@dataclass
class BatchRunSummary:
    """Auditable summary of a sharded, budget-capped evaluation run."""

    shard_index: int
    shard_count: int
    total_jobs_in_shard: int
    completed_runs: int
    resumed_runs: int
    skipped_budget_jobs: int
    total_cost_usd: float
    max_budget_usd: float
    budget_exhausted: bool
    outcomes: list[EvalJobOutcome] = field(default_factory=list)
    drift_flags: list[dict[str, Any]] = field(default_factory=list)
    sha256: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": "ark_batch_eval/v1",
            "shard": f"{self.shard_index + 1}/{self.shard_count}",
            "total_jobs_in_shard": self.total_jobs_in_shard,
            "completed_runs": self.completed_runs,
            "resumed_runs": self.resumed_runs,
            "skipped_budget_jobs": self.skipped_budget_jobs,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "max_budget_usd": self.max_budget_usd,
            "budget_exhausted": self.budget_exhausted,
            "drift_flags": self.drift_flags,
            "sha256": self.sha256,
        }


def select_shard(jobs: Sequence[EvalJob], shard_index: int, shard_count: int) -> list[EvalJob]:
    """Deterministically partition `jobs` into `shard_count` balanced shards."""
    if shard_count < 1 or not 0 <= shard_index < shard_count:
        raise ValueError("Invalid shard_index/shard_count.")
    ordered = sorted(jobs, key=lambda j: (j.job_id, j.model_id, j.benchmark))
    return [job for idx, job in enumerate(ordered) if idx % shard_count == shard_index]


class _ProviderRateLimiter:
    """Deterministic per-provider interval pacer avoiding RPM bursts."""

    def __init__(
        self,
        max_rpm: int,
        clock: Callable[[], float] | None = None,
        sleeper: Callable[[float], None] | None = None,
    ) -> None:
        self._min_interval_s = 60.0 / float(max(1, max_rpm))
        self._clock = clock or time.monotonic
        self._sleeper = sleeper or time.sleep
        self._last_call: dict[str, float] = {}

    def acquire(self, provider: str) -> None:
        now = self._clock()
        prev = self._last_call.get(provider)
        if prev is not None:
            wait = self._min_interval_s - (now - prev)
            if wait > 0:
                self._sleeper(wait)
                now = self._clock()
        self._last_call[provider] = now


class EvaluationBatchScheduler:
    """Run ARK evals with sharding, rate-limiting, budget caps, checkpoints, and drift flags."""

    def __init__(
        self,
        config: BatchScheduleConfig,
        *,
        clock: Callable[[], float] | None = None,
        sleeper: Callable[[float], None] | None = None,
    ) -> None:
        self.config = config
        self._limiter = _ProviderRateLimiter(
            config.max_rpm_per_provider,
            clock=clock,
            sleeper=sleeper,
        )

    def _load_checkpoints(self) -> dict[tuple[str, int], EvalJobOutcome]:
        path = self.config.checkpoint_path
        if not path or not path.is_file():
            return {}
        loaded: dict[tuple[str, int], EvalJobOutcome] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            outcome = EvalJobOutcome(
                job_id=str(row["job_id"]),
                provider=str(row["provider"]),
                model_id=str(row["model_id"]),
                benchmark=str(row["benchmark"]),
                seed=int(row["seed"]),
                passed=bool(row["passed"]),
                score=float(row["score"]),
                actual_cost_usd=float(row["actual_cost_usd"]),
                latency_ms=float(row["latency_ms"]),
                error=row.get("error"),
            )
            loaded[(outcome.job_id, outcome.seed)] = outcome
        return loaded

    def _append_checkpoint(self, outcome: EvalJobOutcome) -> None:
        path = self.config.checkpoint_path
        if not path:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "job_id": outcome.job_id,
            "provider": outcome.provider,
            "model_id": outcome.model_id,
            "benchmark": outcome.benchmark,
            "seed": outcome.seed,
            "passed": outcome.passed,
            "score": outcome.score,
            "actual_cost_usd": outcome.actual_cost_usd,
            "latency_ms": outcome.latency_ms,
            "error": outcome.error,
        }
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def run(
        self,
        jobs: Sequence[EvalJob],
        executor: Callable[[EvalJob, int], EvalJobOutcome],
    ) -> BatchRunSummary:
        """Execute one deterministic shard with budget caps, checkpoint resume, and drift checks."""
        shard_jobs = select_shard(jobs, self.config.shard_index, self.config.shard_count)
        checkpoints = self._load_checkpoints()
        outcomes: list[EvalJobOutcome] = []
        total_cost = 0.0
        resumed = 0
        skipped_budget = 0
        budget_exhausted = False

        for job in shard_jobs:
            for rep in range(self.config.repeats_per_job):
                run_seed = job.seed + rep
                key = (job.job_id, run_seed)
                if key in checkpoints:
                    cached = checkpoints[key]
                    outcomes.append(cached)
                    total_cost += cached.actual_cost_usd
                    resumed += 1
                    continue

                if total_cost + job.estimated_cost_usd > self.config.max_budget_usd + 1e-12:
                    budget_exhausted = True
                    skipped_budget += 1
                    continue

                self._limiter.acquire(job.provider)
                outcome = executor(job, run_seed)
                outcomes.append(outcome)
                total_cost += max(0.0, outcome.actual_cost_usd)
                self._append_checkpoint(outcome)

        # Compute non-determinism / stochastic drift flags across repeated seeds
        scores_by_job: dict[str, list[float]] = {}
        for item in outcomes:
            scores_by_job.setdefault(item.job_id, []).append(item.score)

        drift_flags: list[dict[str, Any]] = []
        for job_id, scores in sorted(scores_by_job.items()):
            if len(scores) >= 2:
                spread = max(scores) - min(scores)
                stdev = statistics.pstdev(scores)
                if spread >= self.config.drift_variance_threshold:
                    drift_flags.append(
                        {
                            "job_id": job_id,
                            "runs": len(scores),
                            "min_score": round(min(scores), 4),
                            "max_score": round(max(scores), 4),
                            "stdev": round(stdev, 4),
                            "status": "NON_DETERMINISTIC_DRIFT",
                        }
                    )

        summary = BatchRunSummary(
            shard_index=self.config.shard_index,
            shard_count=self.config.shard_count,
            total_jobs_in_shard=len(shard_jobs),
            completed_runs=len(outcomes),
            resumed_runs=resumed,
            skipped_budget_jobs=skipped_budget,
            total_cost_usd=round(total_cost, 6),
            max_budget_usd=self.config.max_budget_usd,
            budget_exhausted=budget_exhausted,
            outcomes=outcomes,
            drift_flags=drift_flags,
        )
        canonical = json.dumps(summary.as_dict(), sort_keys=True, separators=(",", ":"))
        summary.sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return summary

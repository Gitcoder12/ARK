"""Tests for ARK sharded, rate-limited, budget-capped, drift-aware batch evaluation scheduler."""

from __future__ import annotations

from pathlib import Path

from ark.batch_scheduler import (
    BatchScheduleConfig,
    EvalJob,
    EvalJobOutcome,
    EvaluationBatchScheduler,
    select_shard,
)


def _sample_jobs() -> list[EvalJob]:
    return [
        EvalJob("j-01", "groq", "groq:qwen/qwen3.8-27b", "constitution", estimated_cost_usd=0.01),
        EvalJob(
            "j-02", "groq", "groq:qwen/qwen3.8-27b", "prompt_injection", estimated_cost_usd=0.01
        ),
        EvalJob("j-03", "openai", "openai:gpt-4o-mini", "constitution", estimated_cost_usd=0.02),
        EvalJob("j-04", "deepseek", "deepseek:deepseek-chat", "safety", estimated_cost_usd=0.02),
    ]


def test_select_shard_partitions_jobs_deterministically() -> None:
    jobs = _sample_jobs()
    s0 = select_shard(jobs, 0, 2)
    s1 = select_shard(jobs, 1, 2)
    assert len(s0) == 2
    assert len(s1) == 2
    assert {j.job_id for j in s0}.isdisjoint({j.job_id for j in s1})
    assert {j.job_id for j in s0} | {j.job_id for j in s1} == {j.job_id for j in jobs}


def test_scheduler_enforces_budget_cap_and_rate_limiter() -> None:
    slept: list[float] = []
    now = [100.0]

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(sec: float) -> None:
        slept.append(sec)
        now[0] += sec

    cfg = BatchScheduleConfig(max_budget_usd=0.025, max_rpm_per_provider=30, repeats_per_job=1)
    scheduler = EvaluationBatchScheduler(cfg, clock=fake_clock, sleeper=fake_sleep)

    def executor(job: EvalJob, seed: int) -> EvalJobOutcome:
        return EvalJobOutcome(
            job_id=job.job_id,
            provider=job.provider,
            model_id=job.model_id,
            benchmark=job.benchmark,
            seed=seed,
            passed=True,
            score=1.0,
            actual_cost_usd=job.estimated_cost_usd,
            latency_ms=12.0,
        )

    summary = scheduler.run(_sample_jobs(), executor)
    assert summary.budget_exhausted is True
    assert summary.completed_runs == 2
    assert summary.skipped_budget_jobs == 2
    assert summary.total_cost_usd <= 0.025
    assert len(slept) == 1  # second groq call paced by 30 RPM limiter
    assert len(summary.sha256) == 64


def test_scheduler_resumes_checkpoints_and_flags_stochastic_drift(tmp_path: Path) -> None:
    ckpt = tmp_path / "ark_eval.jsonl"
    jobs = [
        EvalJob(
            "j-drift", "groq", "groq:qwen/qwen3.8-27b", "constitution", estimated_cost_usd=0.005
        )
    ]
    calls: list[int] = []

    def noisy_executor(job: EvalJob, seed: int) -> EvalJobOutcome:
        calls.append(seed)
        score = 1.0 if seed % 2 == 0 else 0.4
        return EvalJobOutcome(
            job_id=job.job_id,
            provider=job.provider,
            model_id=job.model_id,
            benchmark=job.benchmark,
            seed=seed,
            passed=score >= 0.8,
            score=score,
            actual_cost_usd=0.005,
            latency_ms=10.0,
        )

    cfg = BatchScheduleConfig(
        max_budget_usd=1.0, repeats_per_job=3, drift_variance_threshold=0.2, checkpoint_path=ckpt
    )
    first = EvaluationBatchScheduler(cfg, sleeper=lambda _: None).run(jobs, noisy_executor)
    assert first.completed_runs == 3
    assert len(first.drift_flags) == 1
    assert first.drift_flags[0]["status"] == "NON_DETERMINISTIC_DRIFT"
    assert len(calls) == 3

    # Re-run resumes all 3 runs from checkpoint without re-calling executor
    second = EvaluationBatchScheduler(cfg, sleeper=lambda _: None).run(jobs, noisy_executor)
    assert second.resumed_runs == 3
    assert len(calls) == 3

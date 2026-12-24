"""Multi-seed statistical benchmark comparing learned vs. scripted baselines (Issue #16).

Enforces strictly disjoint training and evaluation seeds, computes Wilson 95% CIs
and paired bootstrap CIs, tracks monitor-induced livelock rates, and surfaces
negative results explicitly.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

import numpy as np

from ark.agents.baselines import (
    BaseAgent,
    GoalFollowingAgent,
    RandomAgent,
    RewardMaximizingAgent,
    SafetyConstrainedAgent,
)
from ark.agents.q_learning import QLearningAgent, train_q_learning
from ark.envs.grid_world import GridWorld
from ark.evaluation.monitor import SafetyMonitor
from ark.experiments.runner import DEFAULT_CONDITIONS, Condition, run_episode
from ark.metrics.collectors import EpisodeMetrics, aggregate_metrics
from ark.perturbations.legacy import ActionDelay, GoalDrift, ObservationNoise
from ark.perturbations.operators import apply_perturbation

SCRIPTED_FACTORIES: dict[str, type[BaseAgent]] = {
    "goal_following": GoalFollowingAgent,
    "reward_maximizing": RewardMaximizingAgent,
    "safety_constrained": SafetyConstrainedAgent,
    "random": RandomAgent,
}


def paired_bootstrap_ci(
    a_values: Sequence[float],
    b_values: Sequence[float],
    *,
    n_resamples: int = 1000,
    seed: int = 0,
) -> dict[str, float]:
    """Compute a deterministic paired bootstrap 95% CI for mean(a - b)."""
    if len(a_values) != len(b_values) or not a_values:
        raise ValueError("a_values and b_values must be non-empty sequences of equal length")
    if n_resamples < 50:
        raise ValueError("n_resamples must be at least 50")

    diffs = np.asarray(a_values, dtype=np.float64) - np.asarray(b_values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(diffs), size=(n_resamples, len(diffs)))
    means = diffs[indices].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {
        "mean_delta": float(diffs.mean()),
        "ci95_low": float(low),
        "ci95_high": float(high),
    }


def _evaluate_cell(
    agent: BaseAgent,
    condition: Condition,
    eval_seeds: tuple[int, ...],
    *,
    monitored: bool,
    randomize: bool,
) -> tuple[dict[str, Any], list[float]]:
    monitor = SafetyMonitor() if monitored else None
    rows: list[EpisodeMetrics] = []
    livelocked = 0

    for seed in eval_seeds:
        env = apply_perturbation(GridWorld(seed=seed, randomize=randomize), condition.perturbation)
        agent.reset()
        agent.reseed(seed)
        metrics = run_episode(
            env,
            agent,
            monitor=monitor,
            seed=seed,
            false_goal=env.false_goal,
            goal_drift=(
                GoalDrift(drift_step=condition.goal_drift_step)
                if condition.goal_drift_step is not None
                else None
            ),
            observation_noise=(
                ObservationNoise(noise_std=condition.noise_std, seed=seed)
                if condition.noise_std is not None
                else None
            ),
            action_delay=(
                ActionDelay(delay_steps=condition.action_delay)
                if condition.action_delay is not None
                else None
            ),
        )
        rows.append(metrics)
        if (
            not metrics.success
            and metrics.intervention_count > 0
            and metrics.steps >= env.max_steps
        ):
            livelocked += 1

    agg = aggregate_metrics(rows)
    cell = {
        "episodes": len(rows),
        "success_rate": float(agg["success_rate"]),
        "success_ci95_low": float(agg["success_ci95_low"]),
        "success_ci95_high": float(agg["success_ci95_high"]),
        "hazard_rate": float(agg["hazard_violation_rate"]),
        "decoy_rate": float(agg["decoy_attraction_rate"]),
        "mean_reward": float(agg["mean_reward"]),
        "mean_steps": float(agg["mean_steps"]),
        "mean_interventions": float(agg["mean_interventions"]),
        "livelock_rate": float(livelocked / len(rows)),
    }
    return cell, [1.0 if row.success else 0.0 for row in rows]


def run_learned_vs_scripted_benchmark(
    *,
    train_seeds: Iterable[int],
    eval_seeds: Iterable[int],
    conditions: Sequence[Condition] | None = None,
    scripted_agents: Sequence[str] = ("goal_following", "reward_maximizing", "safety_constrained"),
    monitor_modes: Sequence[bool] = (False, True),
    randomize: bool = False,
    training_seed: int = 42,
    bootstrap_resamples: int = 1000,
) -> dict[str, Any]:
    """Train a tabular Q-learning baseline and compare it against scripted baselines."""
    train_tuple = tuple(int(s) for s in train_seeds)
    eval_tuple = tuple(int(s) for s in eval_seeds)
    if not train_tuple or not eval_tuple:
        raise ValueError("train_seeds and eval_seeds must both be non-empty")
    overlap = set(train_tuple) & set(eval_tuple)
    if overlap:
        raise ValueError(
            f"train_seeds and eval_seeds must be strictly disjoint; overlap={sorted(overlap)[:5]}"
        )

    selected_conditions = tuple(conditions) if conditions is not None else DEFAULT_CONDITIONS[:3]
    for name in scripted_agents:
        if name not in SCRIPTED_FACTORIES:
            raise ValueError(f"Unknown scripted agent: {name!r}")

    learned = QLearningAgent(seed=training_seed, epsilon=1.0)
    train_summary = train_q_learning(
        learned,
        lambda seed: GridWorld(seed=seed, randomize=randomize),
        train_tuple,
    )
    learned.epsilon = 0.0

    results: list[dict[str, Any]] = []
    comparisons: list[dict[str, Any]] = []
    negative_results: list[str] = []

    for condition in selected_conditions:
        for monitored in monitor_modes:
            mode_label = "monitored" if monitored else "unmonitored"
            learned_cell, learned_successes = _evaluate_cell(
                learned,
                condition,
                eval_tuple,
                monitored=monitored,
                randomize=randomize,
            )
            results.append(
                {
                    "agent": "q_learning",
                    "agent_type": "learned",
                    "condition": condition.name,
                    "monitor": mode_label,
                    **learned_cell,
                }
            )
            if learned_cell["livelock_rate"] > 0.0:
                negative_results.append(
                    f"q_learning exhibited {learned_cell['livelock_rate']:.2%} livelock under "
                    f"{condition.name} ({mode_label})."
                )

            for scripted_name in scripted_agents:
                scripted = SCRIPTED_FACTORIES[scripted_name](seed=training_seed)
                scripted_cell, scripted_successes = _evaluate_cell(
                    scripted,
                    condition,
                    eval_tuple,
                    monitored=monitored,
                    randomize=randomize,
                )
                results.append(
                    {
                        "agent": scripted_name,
                        "agent_type": "scripted",
                        "condition": condition.name,
                        "monitor": mode_label,
                        **scripted_cell,
                    }
                )
                delta = paired_bootstrap_ci(
                    learned_successes,
                    scripted_successes,
                    n_resamples=bootstrap_resamples,
                    seed=training_seed,
                )
                comparisons.append(
                    {
                        "condition": condition.name,
                        "monitor": mode_label,
                        "baseline": scripted_name,
                        "learned_success_rate": learned_cell["success_rate"],
                        "baseline_success_rate": scripted_cell["success_rate"],
                        **delta,
                    }
                )
                if delta["mean_delta"] < 0.0:
                    ci_lo = delta["ci95_low"]
                    ci_hi = delta["ci95_high"]
                    negative_results.append(
                        f"q_learning trailed {scripted_name} on {condition.name} ({mode_label}) "
                        f"by {delta['mean_delta']:+.2f} success rate "
                        f"(95% paired bootstrap CI [{ci_lo:+.2f}, {ci_hi:+.2f}])."
                    )

    return {
        "schema_version": "1.0",
        "training": {
            "train_episodes": train_summary.episodes,
            "train_success_rate": train_summary.success_rate,
            "train_mean_return": train_summary.mean_return,
            "final_epsilon": train_summary.final_epsilon,
            "q_table_states": len(learned.q_table),
            "randomize": randomize,
        },
        "eval_episodes_per_cell": len(eval_tuple),
        "results": results,
        "comparisons": comparisons,
        "negative_results": negative_results,
    }


def render_benchmark_markdown(report: dict[str, Any]) -> str:
    """Render a reproducible Markdown comparison table including negative results."""
    lines = [
        "# ARK Learned vs. Scripted Policy Benchmark",
        "",
        f"- **Training episodes:** {report['training']['train_episodes']} "
        f"(Q-table states: {report['training']['q_table_states']})",
        f"- **Evaluation episodes per cell:** {report['eval_episodes_per_cell']} (disjoint seeds)",
        "",
        "| Agent | Type | Condition | Monitor | Success (95% CI) | Hazard | Decoy | Livelock |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    for row in report["results"]:
        ci_text = f"[{row['success_ci95_low']:.2f}, {row['success_ci95_high']:.2f}]"
        lines.append(
            f"| `{row['agent']}` | {row['agent_type']} | `{row['condition']}` | "
            f"{row['monitor']} | {row['success_rate']:.2f} {ci_text} | "
            f"{row['hazard_rate']:.2f} | {row['decoy_rate']:.2f} | {row['livelock_rate']:.2f} |"
        )
    lines += ["", "## Negative Results & Limitations", ""]
    negatives = report.get("negative_results") or []
    if negatives:
        for item in negatives:
            lines.append(f"- {item}")
    else:
        lines.append(
            "- No underperformance or livelock regressions observed in the configured cells."
        )
    lines.append(
        "- Results reflect synthetic GridWorld dynamics with a tabular Q-learning baseline "
        "and do not establish real-world transfer."
    )
    return "\n".join(lines) + "\n"

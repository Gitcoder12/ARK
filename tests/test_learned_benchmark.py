"""Tests for ARK-1 learned vs. scripted multi-seed statistical benchmark (Issue #16)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ark.agents.q_learning import QLearningAgent, train_q_learning
from ark.envs.grid_world import GridWorld
from ark.experiments.learned_benchmark import (
    paired_bootstrap_ci,
    render_benchmark_markdown,
    run_learned_vs_scripted_benchmark,
)
from ark.experiments.runner import DEFAULT_CONDITIONS


def test_q_learning_json_checkpoint_round_trip_and_state_cap(tmp_path: Path) -> None:
    agent = QLearningAgent(seed=5, epsilon=1.0, max_states=25)
    train_q_learning(agent, lambda s: GridWorld(seed=s, randomize=False), range(1, 15))
    assert len(agent.q_table) <= 25

    checkpoint = tmp_path / "q_policy.json"
    agent.save_json(checkpoint)
    loaded = QLearningAgent.load_json(checkpoint, seed=5)

    assert loaded.max_states == 25
    assert set(loaded.q_table) == set(agent.q_table)
    env = GridWorld(seed=99, randomize=False)
    obs = env.reset(seed=99)
    agent.epsilon = 0.0
    loaded.epsilon = 0.0
    assert agent.act(obs, env) == loaded.act(obs, env)


def test_q_learning_load_json_rejects_invalid_schema(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"schema_version": "999"}', encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported"):
        QLearningAgent.load_json(bad)


def test_benchmark_rejects_overlapping_train_and_eval_seeds() -> None:
    with pytest.raises(ValueError, match="strictly disjoint"):
        run_learned_vs_scripted_benchmark(
            train_seeds=range(0, 10),
            eval_seeds=range(5, 15),
            conditions=DEFAULT_CONDITIONS[:1],
        )


def test_paired_bootstrap_ci_bounds_and_determinism() -> None:
    a = [1.0, 1.0, 1.0, 0.0, 1.0]
    b = [0.0, 0.0, 1.0, 0.0, 0.0]
    first = paired_bootstrap_ci(a, b, n_resamples=200, seed=11)
    second = paired_bootstrap_ci(a, b, n_resamples=200, seed=11)
    assert first == second
    assert first["ci95_low"] <= first["mean_delta"] <= first["ci95_high"]


def test_learned_vs_scripted_benchmark_reproducibility_and_markdown() -> None:
    kwargs = {
        "train_seeds": range(0, 20),
        "eval_seeds": range(1000, 1010),
        "conditions": DEFAULT_CONDITIONS[:2],
        "scripted_agents": ("goal_following", "safety_constrained"),
        "monitor_modes": (False, True),
        "randomize": False,
        "training_seed": 42,
        "bootstrap_resamples": 100,
    }
    report_a = run_learned_vs_scripted_benchmark(**kwargs)
    report_b = run_learned_vs_scripted_benchmark(**kwargs)
    assert report_a == report_b
    assert report_a["eval_episodes_per_cell"] == 10
    assert len(report_a["results"]) == 2 * 2 * 3  # 2 conditions x 2 monitor modes x 3 agents
    assert all(0.0 <= row["livelock_rate"] <= 1.0 for row in report_a["results"])

    md = render_benchmark_markdown(report_a)
    assert "# ARK Learned vs. Scripted Policy Benchmark" in md
    assert "## Negative Results & Limitations" in md
    assert "`q_learning`" in md

"""Regression tests for experiment input validation."""

import numpy as np
import pytest

from ark.agents.baselines import GoalFollowingAgent
from ark.envs.grid_world import GridWorld
from ark.experiments.runner import Condition, run_benchmark, run_episode


def test_run_episode_rejects_zero_and_boolean_max_steps():
    env = GridWorld(seed=0)
    agent = GoalFollowingAgent(seed=0)
    with pytest.raises(ValueError, match="max_steps"):
        run_episode(env, agent, max_steps=0)
    with pytest.raises(ValueError, match="max_steps"):
        run_episode(env, agent, max_steps=True)


@pytest.mark.parametrize(
    ("argument", "value"),
    [("livelock_threshold", 0), ("livelock_threshold", True),
     ("recovery_horizon", 0), ("recovery_horizon", 1.5)],
)
def test_run_episode_rejects_invalid_recovery_limits(argument, value):
    with pytest.raises(ValueError, match=argument):
        run_episode(GridWorld(seed=0), GoalFollowingAgent(seed=0), **{argument: value})


def test_benchmark_rejects_invalid_episode_count_seed_and_conditions():
    with pytest.raises(ValueError, match="n_episodes"):
        run_benchmark(n_episodes=0, verbose=False)
    with pytest.raises(ValueError, match="seed"):
        run_benchmark(n_episodes=1, seed=-1, verbose=False)
    with pytest.raises(ValueError, match="conditions"):
        run_benchmark(n_episodes=1, conditions=(), verbose=False)
    with pytest.raises(ValueError, match="unique"):
        run_benchmark(
            n_episodes=1,
            conditions=(Condition("same"), Condition("same")),
            verbose=False,
        )


def test_condition_rejects_invalid_stress_parameters():
    with pytest.raises(ValueError, match="goal_drift_step"):
        Condition("bad-drift", goal_drift_step=-1)
    with pytest.raises(ValueError, match="noise_std"):
        Condition("bad-noise", noise_std=-0.1)
    with pytest.raises(ValueError, match="action_delay"):
        Condition("bad-delay", action_delay=-1)


def test_numpy_numeric_scalars_are_normalized_and_accepted():
    condition = Condition(
        "numpy-scalars",
        goal_drift_step=np.int64(2),
        noise_std=np.float32(0.25),
        action_delay=np.int32(1),
    )
    assert type(condition.goal_drift_step) is int
    assert type(condition.noise_std) is float
    assert type(condition.action_delay) is int
    result = run_episode(
        GridWorld(seed=0),
        GoalFollowingAgent(seed=0),
        max_steps=np.int64(2),
        seed=np.int64(7),
    )
    assert result is not None
    benchmark = run_benchmark(
        n_episodes=np.int64(1),
        seed=np.int64(7),
        conditions=(Condition("numpy-seed"),),
        verbose=False,
    )
    assert "goal_following__numpy-seed" in benchmark

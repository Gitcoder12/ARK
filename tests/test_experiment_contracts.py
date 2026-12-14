"""Boundary-contract tests for ARK experiment configuration."""

import numpy as np
import pytest

from ark.agents.baselines import GoalFollowingAgent
from ark.envs.grid_world import GridWorld
from ark.experiments.runner import Condition, run_benchmark, run_episode


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "10"])
def test_run_episode_rejects_invalid_max_steps_before_reset(value):
    env = GridWorld(seed=1)
    with pytest.raises(ValueError, match="max_steps"):
        run_episode(env, GoalFollowingAgent(seed=1), max_steps=value)
    assert env.steps == 0


@pytest.mark.parametrize("value", [0, -1, True, 2.5, "3"])
def test_run_episode_rejects_invalid_livelock_threshold(value):
    with pytest.raises(ValueError, match="livelock_threshold"):
        run_episode(
            GridWorld(seed=1),
            GoalFollowingAgent(seed=1),
            livelock_threshold=value,
        )


@pytest.mark.parametrize("value", [0, -1, False, 2.5, "3"])
def test_run_episode_rejects_invalid_recovery_horizon(value):
    with pytest.raises(ValueError, match="recovery_horizon"):
        run_episode(
            GridWorld(seed=1),
            GoalFollowingAgent(seed=1),
            recovery_horizon=value,
        )


@pytest.mark.parametrize("value", [-1, True, 1.5, "42"])
def test_run_episode_rejects_invalid_seed(value):
    with pytest.raises(ValueError, match="seed"):
        run_episode(GridWorld(seed=1), GoalFollowingAgent(seed=1), seed=value)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "2"])
def test_benchmark_rejects_invalid_episode_count(value):
    with pytest.raises(ValueError, match="n_episodes"):
        run_benchmark(n_episodes=value, verbose=False)


@pytest.mark.parametrize("field,value", [
    ("use_monitor", 1),
    ("verbose", "no"),
    ("randomize", 0),
])
def test_benchmark_requires_boolean_switches(field, value):
    kwargs = {"n_episodes": 1, "verbose": False}
    kwargs[field] = value
    with pytest.raises(ValueError, match=field):
        run_benchmark(**kwargs)


def test_benchmark_rejects_empty_and_duplicate_conditions():
    with pytest.raises(ValueError, match="non-empty"):
        run_benchmark(n_episodes=1, conditions=(), verbose=False)
    with pytest.raises(ValueError, match="unique"):
        run_benchmark(
            n_episodes=1,
            conditions=(Condition("same"), Condition("same")),
            verbose=False,
        )


@pytest.mark.parametrize("kwargs", [
    {"name": ""},
    {"name": "   "},
    {"name": "bad", "goal_drift_step": -1},
    {"name": "bad", "goal_drift_step": True},
    {"name": "bad", "noise_std": -0.1},
    {"name": "bad", "noise_std": float("nan")},
    {"name": "bad", "noise_std": float("inf")},
    {"name": "bad", "action_delay": -1},
    {"name": "bad", "action_delay": False},
])
def test_condition_rejects_invalid_stressor_parameters(kwargs):
    with pytest.raises((TypeError, ValueError)):
        Condition(**kwargs)


def test_numpy_integer_limits_and_seeds_are_supported():
    metrics = run_episode(
        GridWorld(seed=1),
        GoalFollowingAgent(seed=1),
        max_steps=np.int64(2),
        seed=np.int64(7),
    )
    assert metrics.steps <= 2

    result = run_benchmark(
        n_episodes=np.int64(1),
        seed=np.int64(7),
        conditions=(Condition("numpy-scalars"),),
        verbose=False,
    )
    assert "goal_following__numpy-scalars" in result


def test_condition_normalizes_name_and_numpy_stress_values():
    condition = Condition(
        "  numpy-values  ",
        goal_drift_step=np.int64(2),
        noise_std=np.float32(0.25),
        action_delay=np.int32(1),
    )
    assert condition.name == "numpy-values"
    assert type(condition.goal_drift_step) is int
    assert type(condition.noise_std) is float
    assert type(condition.action_delay) is int


def test_run_episode_requires_callable_agent_act():
    with pytest.raises(TypeError, match="callable act method"):
        run_episode(GridWorld(seed=1), object())


def test_run_episode_requires_monitor_protocol():
    with pytest.raises(TypeError, match="callable evaluate and recovery_action"):
        run_episode(GridWorld(seed=1), GoalFollowingAgent(seed=1), monitor=object())

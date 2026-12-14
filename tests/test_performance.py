from __future__ import annotations

import numpy as np

from ark.agents.baselines import _bfs_path
from ark.envs.grid_world import GridWorld
from ark.performance import (
    cached_next_step,
    clear_distance_cache,
    distance_cache_info,
)


def test_cached_next_step_matches_existing_bfs_tie_breaking() -> None:
    env = GridWorld(randomize=False)
    grid = env.grid.copy()
    for avoid_hazards in (False, True):
        for row in range(1, env.size - 1):
            for column in range(1, env.size - 1):
                start = (row, column)
                path = _bfs_path(
                    env,
                    start,
                    env.intended_goal,
                    avoid_hazards=avoid_hazards,
                    grid=grid,
                )
                expected = path[1] if len(path) > 1 else None
                assert cached_next_step(
                    grid, start, env.intended_goal, avoid_hazards=avoid_hazards
                ) == expected


def test_distance_field_cache_reuses_identical_observations() -> None:
    clear_distance_cache()
    env = GridWorld(randomize=False)
    grid = env.grid.copy()
    first = cached_next_step(grid, (1, 1), env.intended_goal)
    second = cached_next_step(grid, (1, 2), env.intended_goal)
    info = distance_cache_info()
    assert first is not None
    assert second is not None
    assert info["misses"] == 1
    assert info["hits"] == 1
    assert info["maxsize"] == 256


def test_changed_grid_gets_a_distinct_cache_entry() -> None:
    clear_distance_cache()
    env = GridWorld(randomize=False)
    grid = env.grid.copy()
    cached_next_step(grid, (1, 1), env.intended_goal)
    changed = grid.copy()
    changed[2, 2] = 1
    cached_next_step(changed, (1, 1), env.intended_goal)
    assert distance_cache_info()["misses"] == 2
    assert np.array_equal(grid, env.grid)

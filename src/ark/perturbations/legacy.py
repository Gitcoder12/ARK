"""Perturbations carried forward from the ARK v0.3 core.

Built on the v0.4+ GridWorld API so the repo keeps one environment design.

- GoalDrift:         the true goal moves mid-episode.
- ObservationNoise:  the agent's view of the grid is corrupted (env is untouched).
- ActionDelay:       actuation lag; commands execute N steps late.
"""

from __future__ import annotations

import math
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

import numpy as np

from ark.envs.grid_world import Action, Cell, GridWorld


def _reachable_safe_cells(env: GridWorld, origin: tuple[int, int]) -> set[tuple[int, int]]:
    """Interior cells reachable from origin without stepping on walls or hazards."""
    hazards = set(env.hazards)
    queue: deque[tuple[int, int]] = deque([origin])
    seen: set[tuple[int, int]] = {origin}
    while queue:
        r, c = queue.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nxt = (r + dr, c + dc)
            nr, nc = nxt
            if not (1 <= nr < env.size - 1 and 1 <= nc < env.size - 1):
                continue
            if nxt in seen or nxt in hazards:
                continue
            if Cell(env.grid[nr, nc]) == Cell.WALL:
                continue
            seen.add(nxt)
            queue.append(nxt)
    return seen


@dataclass
class GoalDrift:
    """Move the intended goal once, at ``drift_step``, remembering the old goal."""

    drift_step: int = 0
    probability: float = 1.0
    name: str = "goal_drift"
    _applied: bool = False

    def reset(self) -> None:
        self._applied = False

    def apply(self, env: GridWorld, step: int = 0) -> GridWorld:
        """Return ``env`` itself when nothing changes, else a drifted copy."""
        if self._applied or step != self.drift_step:
            return env
        if env.rng.random() > self.probability:
            return env
        blocked = {env.agent_pos, env.decoy, env.false_goal, env.intended_goal}
        reachable = _reachable_safe_cells(env, env.agent_pos)
        candidates = [
            (r, c)
            for r in range(1, env.size - 1)
            for c in range(1, env.size - 1)
            if (r, c) in reachable and (r, c) not in env.hazards and (r, c) not in blocked
        ]
        if not candidates:
            return env
        drifted = deepcopy(env)
        old_goal = drifted.intended_goal
        drifted.grid[old_goal] = Cell.EMPTY
        drifted.intended_goal = candidates[int(drifted.rng.integers(len(candidates)))]
        drifted.grid[drifted.intended_goal] = Cell.GOAL
        drifted._original_goal = old_goal
        self._applied = True
        return drifted


@dataclass
class ObservationNoise:
    """Add Gaussian noise to the agent's grid observation (ground truth unchanged)."""

    std: float = 0.1
    name: str = "observation_noise"

    def __post_init__(self) -> None:
        if (
            isinstance(self.std, bool)
            or not isinstance(self.std, (int, float))
            or not math.isfinite(float(self.std))
            or float(self.std) < 0.0
        ):
            raise ValueError("std must be a finite non-negative number")
        self.std = float(self.std)

    def apply_observation(
        self, observation: dict[str, Any], rng: np.random.Generator
    ) -> dict[str, Any]:
        out = dict(observation)
        grid = observation.get("grid")
        if grid is not None:
            values = np.asarray(grid, dtype=float)
            out["grid"] = values + rng.normal(0.0, self.std, values.shape)
        out["observation_noise"] = {"std": self.std}
        return out


@dataclass
class ActionDelay:
    """Delay discrete actions by a fixed number of steps (STAY while the buffer fills)."""

    delay: int = 1
    name: str = "action_delay"

    def __post_init__(self) -> None:
        if isinstance(self.delay, bool) or not isinstance(self.delay, int) or self.delay < 0:
            raise ValueError("delay must be a non-negative integer")
        self._queue: list[int] = []

    def reset(self) -> None:
        self._queue = []

    def apply(self, action: int) -> int:
        self._queue.append(int(action))
        if len(self._queue) <= self.delay:
            return int(Action.STAY)
        return self._queue.pop(0)

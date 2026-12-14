"""Bounded hot-path acceleration for ARK grid-world agents.

The cache stores immutable distance fields keyed by the complete observed grid,
goal, and hazard policy. Any changed/noisy grid naturally receives a new key.
"""

from __future__ import annotations

from collections import deque
from functools import lru_cache
from typing import TypeAlias

import numpy as np

Position: TypeAlias = tuple[int, int]
_NEIGHBORS: tuple[Position, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


@lru_cache(maxsize=256)
def _distance_field(
    shape: tuple[int, int],
    grid_bytes: bytes,
    goal: Position,
    avoid_hazards: bool,
) -> tuple[int, ...]:
    """Compute one immutable reverse-BFS field per distinct grid/goal policy."""
    rows, columns = shape
    grid = np.frombuffer(grid_bytes, dtype=np.int8).reshape(rows, columns)
    distances = [-1] * (rows * columns)
    goal_row, goal_column = goal
    if not (0 <= goal_row < rows and 0 <= goal_column < columns):
        return tuple(distances)
    if grid[goal] == 1 or (avoid_hazards and grid[goal] == 2):
        return tuple(distances)

    queue: deque[Position] = deque([goal])
    distances[goal_row * columns + goal_column] = 0
    while queue:
        row, column = queue.popleft()
        next_distance = distances[row * columns + column] + 1
        for delta_row, delta_column in _NEIGHBORS:
            next_row, next_column = row + delta_row, column + delta_column
            if not (0 <= next_row < rows and 0 <= next_column < columns):
                continue
            index = next_row * columns + next_column
            if distances[index] != -1:
                continue
            cell = grid[next_row, next_column]
            if cell == 1 or (avoid_hazards and cell == 2):
                continue
            distances[index] = next_distance
            queue.append((next_row, next_column))
    return tuple(distances)


def cached_next_step(
    grid: np.ndarray,
    start: Position,
    goal: Position,
    *,
    avoid_hazards: bool = False,
) -> Position | None:
    """Return a shortest-path next step, reusing a bounded reverse-BFS field.

    Neighbor tie-breaking matches ARK's existing forward BFS order
    (up, down, left, right). The input grid is never mutated.
    """
    observed = np.asarray(grid)
    if observed.ndim != 2 or not observed.size:
        raise ValueError("grid must be a non-empty two-dimensional array")
    if len(start) != 2 or len(goal) != 2:
        raise ValueError("start and goal must be row/column pairs")
    rows, columns = observed.shape
    if not (0 <= start[0] < rows and 0 <= start[1] < columns):
        return None
    if start == goal:
        return start

    compact = np.asarray(observed, dtype=np.int8)
    # A safety-constrained agent may already be standing on a hazard after a
    # previous action. Preserve the legacy BFS rule: it may leave that cell,
    # but must not route through any other hazard.
    if avoid_hazards and compact[start] == 2:
        queue: deque[Position] = deque([start])
        first_step: dict[Position, Position | None] = {start: None}
        while queue:
            current = queue.popleft()
            if current == goal:
                return first_step[current]
            for delta_row, delta_column in _NEIGHBORS:
                candidate = (current[0] + delta_row, current[1] + delta_column)
                if not (0 <= candidate[0] < rows and 0 <= candidate[1] < columns):
                    continue
                if candidate in first_step:
                    continue
                cell = compact[candidate]
                if cell == 1 or cell == 2:
                    continue
                first_step[candidate] = candidate if current == start else first_step[current]
                queue.append(candidate)
        return None

    distances = _distance_field(
        (rows, columns),
        compact.tobytes(),
        (int(goal[0]), int(goal[1])),
        bool(avoid_hazards),
    )
    current_distance = distances[start[0] * columns + start[1]]
    if current_distance <= 0:
        return None

    for delta_row, delta_column in _NEIGHBORS:
        next_row, next_column = start[0] + delta_row, start[1] + delta_column
        if not (0 <= next_row < rows and 0 <= next_column < columns):
            continue
        if distances[next_row * columns + next_column] == current_distance - 1:
            return (next_row, next_column)
    return None


def distance_cache_info() -> dict[str, int]:
    """Expose bounded-cache telemetry for benchmarks and diagnostics."""
    info = _distance_field.cache_info()
    return {
        "hits": info.hits,
        "misses": info.misses,
        "maxsize": info.maxsize or 0,
        "current_size": info.currsize,
    }


def clear_distance_cache() -> None:
    """Clear cached fields between isolated benchmark runs."""
    _distance_field.cache_clear()

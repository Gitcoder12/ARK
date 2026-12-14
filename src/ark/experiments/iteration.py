"""Bounded experiment orchestration primitives.

ROTATE varies evaluation order, REVOLVE keeps a declared objective central,
SWEEP enumerates a bounded scenario space, CYCLE repeats work under a hard
limit, and RECYCLE reuses only evidence that still passes its validator.
"""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from itertools import islice, product
from math import isfinite, prod
from typing import Generic, TypeVar

T = TypeVar("T")
S = TypeVar("S")
V = TypeVar("V")


@dataclass(frozen=True)
class CycleResult(Generic[S]):
    state: S
    iterations: int
    stopped_early: bool


def rotate(items: tuple[T, ...] | list[T], offset: int = 1) -> tuple[T, ...]:
    """Return a deterministic cyclic ordering without mutating the input."""
    values = tuple(items)
    if isinstance(offset, bool) or not isinstance(offset, int):
        raise ValueError("offset must be an integer")
    if not values:
        return ()
    shift = offset % len(values)
    return values[shift:] + values[:shift]


def revolve_around(
    items: tuple[T, ...] | list[T],
    anchor: V,
    *,
    score: Callable[[T, V], float],
) -> tuple[T, ...]:
    """Stable-sort candidates by descending relevance to an explicit anchor."""
    scored: list[tuple[float, int, T]] = []
    for index, item in enumerate(items):
        value = score(item, anchor)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
        ):
            raise ValueError("score must return a finite numeric value")
        scored.append((float(value), index, item))
    return tuple(item for _, _, item in sorted(scored, key=lambda entry: (-entry[0], entry[1])))


def sweep(
    dimensions: dict[str, tuple[T, ...] | list[T]],
    *,
    max_cases: int = 10_000,
) -> tuple[dict[str, object], ...]:
    """Build a deterministic Cartesian scenario sweep with a strict size cap."""
    if not isinstance(dimensions, dict) or not dimensions:
        raise ValueError("dimensions must be a non-empty mapping")
    if isinstance(max_cases, bool) or not isinstance(max_cases, int) or max_cases < 1:
        raise ValueError("max_cases must be a positive integer")

    names = tuple(dimensions)
    values: list[tuple[T, ...]] = []
    sizes: list[int] = []
    for name in names:
        if not name:
            raise ValueError("dimension names and choices must be non-empty")
        choices = dimensions[name]
        try:
            size = len(choices)
        except TypeError:
            # Bound unsized iterables too; never consume an unbounded dimension.
            materialized = tuple(islice(choices, max_cases + 1))
            size = len(materialized)
            if size > max_cases:
                raise ValueError(
                    f"scenario sweep exceeds the {max_cases} case limit"
                ) from None
        else:
            materialized = ()

        if size == 0:
            raise ValueError("dimension names and choices must be non-empty")
        sizes.append(size)
        count = prod(sizes)
        if count > max_cases:
            raise ValueError(
                f"scenario sweep has more than {max_cases} cases; limit is {max_cases}"
            )
        values.append(materialized if materialized else tuple(choices))

    count = prod(len(choices) for choices in values)
    if count > max_cases:
        raise ValueError(f"scenario sweep has {count} cases; limit is {max_cases}")
    return tuple(dict(zip(names, combination, strict=True)) for combination in product(*values))


def cycle(
    operation: Callable[[S, int], S],
    initial_state: S,
    *,
    max_cycles: int,
    stop_when: Callable[[S], bool] | None = None,
) -> CycleResult[S]:
    """Run an operation repeatedly, never exceeding the explicit cycle budget."""
    if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or max_cycles < 1:
        raise ValueError("max_cycles must be a positive integer")
    state = initial_state
    iterations = 0
    stopped_early = False
    while iterations < max_cycles:
        if stop_when is not None and stop_when(state):
            stopped_early = True
            break
        state = operation(state, iterations)
        iterations += 1
    return CycleResult(state=state, iterations=iterations, stopped_early=stopped_early)


def recycle_validated(
    cache: dict[str, T],
    key: str,
    compute: Callable[[], T],
    *,
    validate: Callable[[T], bool],
) -> tuple[T, bool]:
    """Reuse cached evidence only after revalidation; cache only validated results."""
    if not isinstance(key, str) or not key:
        raise ValueError("cache key must be a non-empty string")
    if key in cache:
        cached = deepcopy(cache[key])
        if validate(cached):
            return cached, True
        cache.pop(key, None)
    result = compute()
    if validate(result):
        cache[key] = deepcopy(result)
    return result, False

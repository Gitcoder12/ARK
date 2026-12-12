"""Synthetic model of common-mode failure in multi-reviewer panels.

This is an analytical research toy, not an empirical estimate of real model
correlation and not ARK's production approval policy.
"""

from __future__ import annotations

import math


def majority_miss_probability(
    reviewers: int,
    conditional_miss_rate: float,
    common_mode_failure_rate: float = 0.0,
    *,
    required_misses: int | None = None,
) -> float:
    """Return the probability that a reviewer panel misses a hazard.

    With probability common_mode_failure_rate, every reviewer misses the
    hazard due to one shared failure. Otherwise, reviewers fail independently
    with probability conditional_miss_rate.

    By default, a panel miss requires a strict majority of reviewers to miss.
    This model is intentionally simple: it demonstrates why adding reviewers
    cannot eliminate common-mode failure. It does not estimate real-world
    reviewer correlations.
    """
    if isinstance(reviewers, bool) or not isinstance(reviewers, int) or reviewers < 1:
        raise ValueError("reviewers must be a positive integer")

    for name, value in (
        ("conditional_miss_rate", conditional_miss_rate),
        ("common_mode_failure_rate", common_mode_failure_rate),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0.0 <= value <= 1.0
        ):
            raise ValueError(f"{name} must be a finite number between 0 and 1")

    threshold = reviewers // 2 + 1 if required_misses is None else required_misses
    if isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError("required_misses must be an integer")
    if not 1 <= threshold <= reviewers:
        raise ValueError("required_misses must be between 1 and reviewers")

    p = float(conditional_miss_rate)
    independent_tail = sum(
        math.comb(reviewers, misses)
        * (p**misses)
        * ((1.0 - p) ** (reviewers - misses))
        for misses in range(threshold, reviewers + 1)
    )
    common_mode = float(common_mode_failure_rate)
    return common_mode + (1.0 - common_mode) * independent_tail

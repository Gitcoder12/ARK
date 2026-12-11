"""Tests for the synthetic common-mode panel reliability model."""

import pytest

from ark.research.panel_reliability import majority_miss_probability


def test_independent_majority_miss_probability_falls_with_more_reviewers():
    small = majority_miss_probability(3, 0.2)
    large = majority_miss_probability(9, 0.2)

    assert small == pytest.approx(0.104)
    assert large == pytest.approx(0.01958144)
    assert large < small


def test_common_mode_failure_creates_a_nonzero_floor():
    floor = 0.2
    result = majority_miss_probability(
        15,
        conditional_miss_rate=0.2,
        common_mode_failure_rate=floor,
    )

    assert result >= floor
    assert result == pytest.approx(0.2033917997678592)
    assert result > majority_miss_probability(15, 0.2)


def test_one_reviewer_matches_the_mixture_probability():
    result = majority_miss_probability(
        1,
        conditional_miss_rate=0.2,
        common_mode_failure_rate=0.1,
    )

    assert result == pytest.approx(0.28)


def test_explicit_miss_threshold_is_supported():
    result = majority_miss_probability(
        5,
        conditional_miss_rate=0.2,
        required_misses=5,
    )

    assert result == pytest.approx(0.2**5)


@pytest.mark.parametrize(
    ("reviewers", "conditional", "common", "threshold"),
    [
        (0, 0.2, 0.0, None),
        (True, 0.2, 0.0, None),
        (3, -0.1, 0.0, None),
        (3, 1.1, 0.0, None),
        (3, 0.2, -0.1, None),
        (3, 0.2, 1.1, None),
        (3, 0.2, 0.0, 0),
        (3, 0.2, 0.0, 4),
        (3, 0.2, 0.0, True),
    ],
)
def test_invalid_parameters_are_rejected(reviewers, conditional, common, threshold):
    with pytest.raises(ValueError):
        majority_miss_probability(
            reviewers,
            conditional,
            common,
            required_misses=threshold,
        )

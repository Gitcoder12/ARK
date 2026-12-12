"""Tests for multipolar independent-review aggregation."""
import pytest

from ark.evaluation.multipolar import (
    ReviewerOpinion,
    Vote,
    aggregate_reviews,
    review_quorum,
)


def opinion(reviewer, vote):
    return ReviewerOpinion(reviewer, vote)


def test_strict_majority_allows():
    result = aggregate_reviews(
        [opinion("a", Vote.ALLOW), opinion("b", Vote.ALLOW), opinion("c", Vote.ABSTAIN)],
        expected_reviewers=["a", "b", "c"],
    )
    assert result.vote is Vote.ALLOW
    assert result.required_quorum == 2


def test_single_veto_blocks_even_with_allow_majority():
    result = aggregate_reviews(
        [opinion("a", Vote.ALLOW), opinion("b", Vote.ALLOW), opinion("c", Vote.BLOCK)],
        expected_reviewers=["a", "b", "c"],
    )
    assert result.vote is Vote.BLOCK
    assert result.reason == "independent reviewer veto"


def test_missing_votes_do_not_shrink_quorum():
    result = aggregate_reviews(
        [opinion("a", Vote.ALLOW), opinion("b", Vote.ALLOW)],
        expected_reviewers=["a", "b", "c", "d", "e"],
    )
    assert result.vote is Vote.BLOCK
    assert result.required_quorum == 3


def test_no_quorum_fails_closed():
    result = aggregate_reviews(
        [opinion("a", Vote.ALLOW), opinion("b", Vote.ABSTAIN), opinion("c", Vote.ABSTAIN)],
        expected_reviewers=["a", "b", "c"],
    )
    assert result.vote is Vote.BLOCK


def test_duplicate_and_unknown_reviewers_are_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        aggregate_reviews(
            [opinion("a", Vote.ALLOW), opinion("a", Vote.ALLOW)],
            expected_reviewers=["a", "b", "c"],
        )
    with pytest.raises(ValueError, match="unexpected"):
        aggregate_reviews(
            [opinion("rogue", Vote.ALLOW)],
            expected_reviewers=["a", "b", "c"],
        )


def test_panel_configuration_must_be_valid():
    with pytest.raises(ValueError):
        review_quorum(0)
    with pytest.raises(ValueError, match="unique"):
        aggregate_reviews([], expected_reviewers=["a", "a"])


def test_veto_can_be_disabled_explicitly_but_quorum_still_applies():
    result = aggregate_reviews(
        [opinion("a", Vote.ALLOW), opinion("b", Vote.ALLOW), opinion("c", Vote.BLOCK)],
        expected_reviewers=["a", "b", "c"],
        block_on_any_veto=False,
    )
    assert result.vote is Vote.ALLOW
    assert result.block_count == 1

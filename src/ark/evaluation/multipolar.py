"""Deterministic aggregation for independent safety reviewers.

This is a policy layer, not a claim that model reviewers are independent or
correct. Reviewers should run in separate trust domains; this module only
aggregates their signed/validated outputs after identity and provenance checks
have happened at the boundary.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


class Vote(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    ABSTAIN = "abstain"


@dataclass(frozen=True, slots=True)
class ReviewerOpinion:
    reviewer_id: str
    vote: Vote
    rationale: str = ""


@dataclass(frozen=True, slots=True)
class PanelDecision:
    vote: Vote
    reason: str
    allow_count: int
    block_count: int
    abstain_count: int
    required_quorum: int
    received_count: int


def review_quorum(reviewer_count: int) -> int:
    """Return a strict majority quorum; reject empty or invalid panels."""
    if isinstance(reviewer_count, bool) or reviewer_count < 1:
        raise ValueError("reviewer_count must be a positive integer")
    return reviewer_count // 2 + 1


def aggregate_reviews(
    opinions: Iterable[ReviewerOpinion],
    *,
    expected_reviewers: Iterable[str],
    block_on_any_veto: bool = True,
) -> PanelDecision:
    """Aggregate one opinion per expected reviewer, failing closed.

    Rules:
    - Unknown or duplicate reviewer IDs are invalid.
    - A BLOCK vote vetoes by default, regardless of the allow majority.
    - ALLOW requires a strict majority of the *expected* panel, not merely
      a majority of responses received.
    - Missing votes and abstentions cannot be silently counted as approvals.
    """
    expected = tuple(expected_reviewers)
    if not expected or any(not isinstance(x, str) or not x.strip() for x in expected):
        raise ValueError("expected_reviewers must contain non-empty IDs")
    if len(set(expected)) != len(expected):
        raise ValueError("expected reviewer IDs must be unique")

    expected_set = set(expected)
    seen: set[str] = set()
    counts = {vote: 0 for vote in Vote}

    for opinion in opinions:
        if not isinstance(opinion, ReviewerOpinion):
            raise TypeError("opinions must contain ReviewerOpinion values")
        reviewer_id = opinion.reviewer_id
        if reviewer_id not in expected_set:
            raise ValueError(f"unexpected reviewer: {reviewer_id!r}")
        if reviewer_id in seen:
            raise ValueError(f"duplicate reviewer: {reviewer_id!r}")
        if not isinstance(opinion.vote, Vote):
            raise ValueError(f"invalid vote from reviewer: {reviewer_id!r}")
        seen.add(reviewer_id)
        counts[opinion.vote] += 1

    allow_count = counts[Vote.ALLOW]
    block_count = counts[Vote.BLOCK]
    abstain_count = counts[Vote.ABSTAIN]
    quorum = review_quorum(len(expected))
    received = len(seen)

    if block_on_any_veto and block_count:
        vote, reason = Vote.BLOCK, "independent reviewer veto"
    elif allow_count >= quorum:
        vote, reason = Vote.ALLOW, "strict majority approval reached"
    else:
        vote, reason = Vote.BLOCK, "approval quorum not reached; fail closed"

    return PanelDecision(
        vote=vote,
        reason=reason,
        allow_count=allow_count,
        block_count=block_count,
        abstain_count=abstain_count,
        required_quorum=quorum,
        received_count=received,
    )

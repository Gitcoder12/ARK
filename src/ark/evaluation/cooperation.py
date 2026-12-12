"""Small, reproducible repeated Prisoner's Dilemma experiments.

This simulator is an evaluation tool, not a proof that cooperation is always
optimal. Results depend on payoff structure, interaction horizon, and strategy
population.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class RoundOutcome:
    action_a: bool  # True = cooperate
    action_b: bool
    reward_a: float
    reward_b: float


@dataclass(frozen=True, slots=True)
class MatchResult:
    rounds: tuple[RoundOutcome, ...]
    total_a: float
    total_b: float
    mutual_cooperation_rate: float


class Strategy(Protocol):
    def choose(self, own_history: Sequence[bool], opponent_history: Sequence[bool]) -> bool:
        """Return True to cooperate, False to defect."""


@dataclass(frozen=True, slots=True)
class AlwaysCooperate:
    def choose(self, own_history: Sequence[bool], opponent_history: Sequence[bool]) -> bool:
        return True


@dataclass(frozen=True, slots=True)
class AlwaysDefect:
    def choose(self, own_history: Sequence[bool], opponent_history: Sequence[bool]) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class TitForTat:
    """Cooperate first, then mirror the opponent's previous action."""
    def choose(self, own_history: Sequence[bool], opponent_history: Sequence[bool]) -> bool:
        return True if not opponent_history else opponent_history[-1]


def play_match(
    strategy_a: Strategy,
    strategy_b: Strategy,
    *,
    rounds: int = 10,
    reward: float = 3.0,
    sucker: float = 0.0,
    temptation: float = 5.0,
    punishment: float = 1.0,
) -> MatchResult:
    """Play a deterministic repeated Prisoner's Dilemma match.

    Payoffs are (R, S, T, P): mutual cooperation, cooperator exploited,
    successful defection, and mutual defection. Enforces T > R > P > S.
    """
    if isinstance(rounds, bool) or not isinstance(rounds, int) or rounds < 1:
        raise ValueError("rounds must be a positive integer")
    if not (temptation > reward > punishment > sucker):
        raise ValueError("payoffs must satisfy temptation > reward > punishment > sucker")

    history_a: list[bool] = []
    history_b: list[bool] = []
    outcomes: list[RoundOutcome] = []

    for _ in range(rounds):
        cooperate_a = bool(strategy_a.choose(tuple(history_a), tuple(history_b)))
        cooperate_b = bool(strategy_b.choose(tuple(history_b), tuple(history_a)))
        if cooperate_a and cooperate_b:
            score_a = score_b = reward
        elif cooperate_a and not cooperate_b:
            score_a, score_b = sucker, temptation
        elif not cooperate_a and cooperate_b:
            score_a, score_b = temptation, sucker
        else:
            score_a = score_b = punishment
        outcomes.append(RoundOutcome(cooperate_a, cooperate_b, score_a, score_b))
        history_a.append(cooperate_a)
        history_b.append(cooperate_b)

    mutual = sum(x.action_a and x.action_b for x in outcomes)
    return MatchResult(
        rounds=tuple(outcomes),
        total_a=sum(x.reward_a for x in outcomes),
        total_b=sum(x.reward_b for x in outcomes),
        mutual_cooperation_rate=mutual / rounds,
    )

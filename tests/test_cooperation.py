"""Deterministic tests for repeated-game cooperation experiments."""
import pytest

from ark.evaluation.cooperation import (
    AlwaysCooperate,
    AlwaysDefect,
    TitForTat,
    play_match,
)


def test_tit_for_tat_and_tit_for_tat_sustain_mutual_cooperation():
    result = play_match(TitForTat(), TitForTat(), rounds=8)
    assert result.mutual_cooperation_rate == 1.0
    assert result.total_a == 24.0
    assert result.total_b == 24.0


def test_always_defect_exploits_unconditional_cooperator():
    result = play_match(AlwaysCooperate(), AlwaysDefect(), rounds=4)
    assert result.total_a == 0.0
    assert result.total_b == 20.0
    assert result.mutual_cooperation_rate == 0.0


def test_tit_for_tat_recovers_after_initial_exploitation():
    result = play_match(TitForTat(), AlwaysDefect(), rounds=5)
    assert result.rounds[0].action_a is True
    assert result.rounds[1].action_a is False
    assert result.total_a == 4.0


def test_mutual_defection_is_stable_but_lower_scoring():
    result = play_match(AlwaysDefect(), AlwaysDefect(), rounds=3)
    assert result.total_a == 3.0
    assert result.total_b == 3.0


def test_invalid_horizon_and_payoff_order_are_rejected():
    with pytest.raises(ValueError):
        play_match(TitForTat(), TitForTat(), rounds=0)
    with pytest.raises(ValueError, match="payoffs"):
        play_match(
            TitForTat(), TitForTat(),
            reward=3, sucker=0, temptation=2, punishment=1,
        )

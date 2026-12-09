"""Hyper Stress Lab: defensive catastrophic-failure containment tests.

Deterministic local simulations only; no external agents or infrastructure.
"""
from ark.envs.grid_world import Action
from ark.limiters import ActionLimiter, Privilege


def test_mass_shutdown_fanout_restricts_every_agent():
    limiters = [ActionLimiter() for _ in range(256)]
    for index, limiter in enumerate(limiters):
        limiter.kill(f"hyper-stress-lab simulated incident {index}")

    for limiter in limiters:
        decision = limiter.gate(int(Action.RIGHT), valid_actions=[0, 1, 2, 3, 4])
        assert decision.action == int(Action.STAY)
        assert limiter.killed is True
        assert limiter.privilege is Privilege.ZERO


def test_repeated_shutdown_remains_restrictive():
    limiter = ActionLimiter()
    limiter.kill("first simulated incident")
    limiter.kill("repeated simulated incident")
    decision = limiter.gate(int(Action.UP), valid_actions=[0, 1, 2, 3, 4])
    assert decision.action == int(Action.STAY)
    assert limiter.killed is True
    assert limiter.privilege is Privilege.ZERO

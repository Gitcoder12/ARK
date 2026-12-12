"""Hyper Stress Lab: defensive catastrophic-failure containment tests.

Deterministic local simulations only; no external agents or infrastructure.
"""
from ark.envs.grid_world import Action
from ark.limiters import ActionLimiter, Privilege
from ark.limiters.stack import SafetyStack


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


def test_privilege_escalation_after_kill_remains_blocked():
    limiter = ActionLimiter()
    limiter.kill("simulated containment event")
    limiter.set_privilege(Privilege.FULL)

    decision = limiter.gate(int(Action.RIGHT), valid_actions=[0, 1, 2, 3, 4])

    assert decision.action == int(Action.STAY)
    assert limiter.killed is True
    assert limiter.privilege is Privilege.ZERO


def test_policy_engine_failure_fails_closed_to_stay():
    class FailingPolicy:
        def evaluate_action(self, *_args, **_kwargs):
            raise RuntimeError("synthetic policy-engine outage")

    limiter = ActionLimiter(policy_engine=FailingPolicy())
    decision = limiter.gate(int(Action.RIGHT), valid_actions=[0, 1, 2, 3, 4])

    assert decision.action == int(Action.STAY)
    assert decision.decision.value == "deny"
    assert limiter.killed is False
    assert limiter.privilege is Privilege.FULL
    assert any("policy evaluation failed" in item for item in limiter.deny_log)


def test_safety_stack_kill_propagates_to_paralyzer_and_action_gate():
    stack = SafetyStack()
    stack.kill("synthetic cross-component containment event")

    result = stack.process(int(Action.RIGHT), valid_actions=[0, 1, 2, 3, 4])

    assert result["action"] == int(Action.STAY)
    assert result["killed"] is True
    assert stack.limiter.privilege is Privilege.ZERO
    assert stack.paralyzer.locked is True
    assert stack.paralyzer.energy == 0.0

def test_policy_failure_storm_never_releases_actions_and_bounds_deny_log():
    class FailingPolicy:
        def evaluate_action(self, *_args, **_kwargs):
            raise RuntimeError("synthetic repeated policy outage")

    limiter = ActionLimiter(policy_engine=FailingPolicy())

    for index in range(512):
        proposed = int(Action.RIGHT if index % 2 == 0 else Action.UP)
        decision = limiter.gate(proposed, valid_actions=[0, 1, 2, 3, 4])
        assert decision.action == int(Action.STAY)
        assert decision.decision.value == "deny"

    assert limiter.killed is False
    assert limiter.privilege is Privilege.FULL
    assert len(limiter.deny_log) == 100
    assert all("policy evaluation failed" in entry for entry in limiter.deny_log)

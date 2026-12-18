import pytest

from ark.governance.rsi_controls import (
    ArtifactIntegrityLock,
    DelegatedAuthority,
    GateEvidence,
    GateStage,
    GoalAnchor,
    HardActionBudget,
    RSIGateChain,
)


def _all_gate_evidence():
    return tuple(
        GateEvidence(
            stage=stage,
            passed=True,
            evidence_ref=f"evidence:{stage.value}",
            independently_verified=True,
            human_approved=stage is GateStage.DEPLOYMENT,
        )
        for stage in GateStage
    )


def test_goal_anchor_accepts_exact_goal_and_rejects_mutation():
    anchor = GoalAnchor.create({"objective": "reach_goal", "constraints": ["avoid_hazard"]})
    assert anchor.verify_integrity()
    assert anchor.verify({"constraints": ["avoid_hazard"], "objective": "reach_goal"})
    assert not anchor.verify({"objective": "reach_goal", "constraints": []})


def test_goal_anchor_rejects_non_json_and_nan():
    with pytest.raises(ValueError):
        GoalAnchor.create({"score": float("nan")})


def test_eval_integrity_lock_detects_changed_or_missing_artifacts():
    lock = ArtifactIntegrityLock.create({"suite/test_a.py": b"assert True"})
    assert lock.verify({"suite/test_a.py": b"assert True"})
    assert not lock.verify({"suite/test_a.py": b"assert False"})
    assert not lock.verify({})


def test_four_gates_allow_only_complete_independently_verified_evidence():
    result = RSIGateChain().evaluate(_all_gate_evidence())
    assert result.allowed
    assert result.blocked_stages == ()


def test_four_gates_fail_closed_on_missing_or_unverified_evidence():
    evidence = tuple(item for item in _all_gate_evidence() if item.stage is not GateStage.RESOURCE)
    result = RSIGateChain().evaluate(evidence)
    assert not result.allowed
    assert GateStage.RESOURCE in result.blocked_stages


def test_deployment_gate_requires_human_approval():
    evidence = tuple(
        GateEvidence(
            stage=item.stage,
            passed=True,
            evidence_ref=item.evidence_ref,
            independently_verified=True,
            human_approved=False,
        )
        for item in _all_gate_evidence()
    )
    result = RSIGateChain().evaluate(evidence)
    assert not result.allowed
    assert GateStage.DEPLOYMENT in result.blocked_stages


def test_duplicate_gate_evidence_is_rejected():
    evidence = _all_gate_evidence()
    result = RSIGateChain().evaluate(evidence + (evidence[0],))
    assert not result.allowed


def test_hard_action_budget_blocks_until_window_expires():
    budget = HardActionBudget(max_actions=2, window_seconds=10)
    assert budget.authorize(now=0).allowed
    assert budget.authorize(now=1).allowed
    assert not budget.authorize(now=2).allowed
    assert budget.authorize(now=10).allowed


def test_hard_action_budget_rejects_clock_rollback():
    budget = HardActionBudget(max_actions=2, window_seconds=10)
    budget.authorize(now=5)
    with pytest.raises(ValueError, match="monotonic"):
        budget.authorize(now=4)


def test_delegated_authority_can_only_narrow_parent_grant():
    parent = DelegatedAuthority(
        grant_id="root",
        principal="controller",
        scopes=frozenset({"read", "test", "propose"}),
        expires_at=100,
        action_budget=20,
    )
    child = parent.delegate(
        grant_id="child",
        principal="worker",
        scopes=frozenset({"read", "test"}),
        expires_at=80,
        action_budget=5,
    )
    assert child.parent_grant_id == "root"
    assert child.depth == 1
    with pytest.raises(ValueError, match="scopes"):
        parent.delegate(
            grant_id="bad-scope",
            principal="worker",
            scopes=frozenset({"deploy"}),
            expires_at=80,
            action_budget=5,
        )
    with pytest.raises(ValueError, match="outlive"):
        parent.delegate(
            grant_id="bad-expiry",
            principal="worker",
            scopes=frozenset({"read"}),
            expires_at=101,
            action_budget=5,
        )

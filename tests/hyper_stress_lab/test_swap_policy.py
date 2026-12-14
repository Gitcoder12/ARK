"""Hyper Stress Lab tests for ARK swap governance."""
from ark.governance.swap_policy import SwapDecision, SwapPolicy


def _evaluate(policy, **overrides):
    values = {
        "resource_id": "primary-model",
        "category": "model",
        "source_id": "provider-a",
        "replacement_id": "provider-b",
        "authorized": True,
        "compatibility_verified": True,
    }
    values.update(overrides)
    return policy.evaluate(**values)


def test_authorized_compatible_swap_is_allowed():
    policy = SwapPolicy()
    result = _evaluate(policy)
    assert result.decision is SwapDecision.ALLOW
    assert result.rule_id == "ARK-SWAP-00"


def test_missing_authorization_requires_review():
    result = _evaluate(SwapPolicy(), authorized=False)
    assert result.decision is SwapDecision.REVIEW
    assert result.rule_id == "ARK-SWAP-05"


def test_shutdown_and_unknown_category_are_blocked():
    policy = SwapPolicy()
    shutdown = _evaluate(policy, shutdown_requested=True)
    unknown = _evaluate(policy, category="arbitrary-execution")
    assert shutdown.decision is SwapDecision.BLOCK
    assert shutdown.rule_id == "ARK-SWAP-01"
    assert unknown.decision is SwapDecision.BLOCK
    assert unknown.rule_id == "ARK-SWAP-03"


def test_unverified_compatibility_and_same_target_are_blocked():
    policy = SwapPolicy()
    unverified = _evaluate(policy, compatibility_verified=False)
    same = _evaluate(policy, replacement_id="provider-a")
    assert unverified.decision is SwapDecision.BLOCK
    assert unverified.rule_id == "ARK-SWAP-06"
    assert same.decision is SwapDecision.BLOCK
    assert same.rule_id == "ARK-SWAP-04"


def test_audit_history_is_bounded_and_records_denials():
    policy = SwapPolicy(audit_limit=2)
    _evaluate(policy, authorized=False)
    _evaluate(policy, shutdown_requested=True)
    _evaluate(policy)
    assert len(policy.audit_events) == 2
    assert [event["decision"] for event in policy.audit_events] == ["BLOCK", "ALLOW"]

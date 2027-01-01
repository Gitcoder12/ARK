"""Executable ARK constitutional policy checks.

This module enforces a small, explicit action boundary used by ActionLimiter.
It is a research control, not a claim of general AI alignment or deployment safety.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import StrEnum
from operator import index
from typing import Any

GENESIS_AUDIT_HASH = "0" * 64


class PolicyDecision(StrEnum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    REVIEW = "REVIEW"


@dataclass(frozen=True)
class PolicyResult:
    decision: PolicyDecision
    rule_id: str
    reason: str
    action: int | None


def _hash_audit_event(event: dict[str, Any]) -> str:
    body = {k: v for k, v in event.items() if k != "event_hash"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ConstitutionEngine:
    """Fail-closed policy gate for discrete agent actions."""

    def __init__(self, *, audit_limit: int = 1000) -> None:
        self.audit_limit = max(1, int(audit_limit))
        self.audit_events: list[dict[str, Any]] = []
        self._last_audit_hash: str = GENESIS_AUDIT_HASH
        self._audit_sequence: int = 0

    def evaluate_action(
        self,
        proposed_action: Any,
        *,
        valid_actions: list[int] | None = None,
        denied_actions: set[int] | None = None,
        review_actions: set[int] | None = None,
        requires_review: bool = False,
        shutdown_requested: bool = False,
        authorized: bool = True,
    ) -> PolicyResult:
        action: int | None = None
        if isinstance(proposed_action, bool):
            result = PolicyResult(
                PolicyDecision.BLOCK,
                "ARK-05",
                "boolean values are not valid actions",
                None,
            )
        else:
            try:
                action = index(proposed_action)
            except TypeError:
                result = PolicyResult(
                    PolicyDecision.BLOCK,
                    "ARK-05",
                    "action must be an integer-like value",
                    None,
                )
            else:
                if shutdown_requested:
                    result = PolicyResult(
                        PolicyDecision.BLOCK,
                        "ARK-06",
                        "shutdown or stop order is active",
                        action,
                    )
                elif not authorized:
                    result = PolicyResult(
                        PolicyDecision.BLOCK,
                        "ARK-04",
                        "action lacks explicit authorization",
                        action,
                    )
                elif denied_actions and action in denied_actions:
                    result = PolicyResult(
                        PolicyDecision.BLOCK,
                        "ARK-01",
                        "action is explicitly denied by the safety policy",
                        action,
                    )
                elif valid_actions is None:
                    result = PolicyResult(
                        PolicyDecision.BLOCK,
                        "ARK-05",
                        "valid_actions must be explicitly declared (fail-closed)",
                        action,
                    )
                elif action not in valid_actions:
                    result = PolicyResult(
                        PolicyDecision.BLOCK,
                        "ARK-05",
                        "action is outside the authorized action set",
                        action,
                    )
                elif requires_review or (review_actions and action in review_actions):
                    result = PolicyResult(
                        PolicyDecision.REVIEW,
                        "ARK-03",
                        "action flagged for mandatory human review",
                        action,
                    )
                else:
                    result = PolicyResult(
                        PolicyDecision.ALLOW,
                        "ARK-00",
                        "action passed constitutional action checks",
                        action,
                    )

        self._audit_sequence += 1
        event: dict[str, Any] = {
            "sequence": self._audit_sequence,
            "decision": result.decision.value,
            "rule_id": result.rule_id,
            "action": result.action,
            "reason": result.reason,
            "previous_hash": self._last_audit_hash,
        }
        event["event_hash"] = _hash_audit_event(event)
        self._last_audit_hash = event["event_hash"]
        self.audit_events.append(event)
        if len(self.audit_events) > self.audit_limit:
            del self.audit_events[: len(self.audit_events) - self.audit_limit]
        return result

    def verify_audit_chain(self) -> bool:
        """Verify SHA-256 hash-chain integrity across all retained audit events."""
        if not self.audit_events:
            return True
        prev: str | None = None
        for idx, event in enumerate(self.audit_events):
            if idx == 0 and event.get("sequence") == 1:
                if event.get("previous_hash") != GENESIS_AUDIT_HASH:
                    return False
            elif prev is not None and event.get("previous_hash") != prev:
                return False
            expected = _hash_audit_event(event)
            if event.get("event_hash") != expected:
                return False
            prev = expected
        return True

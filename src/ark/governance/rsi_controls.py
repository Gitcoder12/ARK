"""Fail-closed primitives for bounded recursive-improvement experiments.

These controls are deterministic policy helpers. They are not OS isolation,
credential revocation, trusted human identity, or a production deployment gateway.
Callers must place enforcement outside the agent's control boundary.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite
from typing import Any


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("value must be finite, JSON-serializable data") from exc


@dataclass(frozen=True, slots=True)
class GoalAnchor:
    """Read-only goal snapshot whose integrity can be checked by its digest."""

    digest: str
    canonical_spec: bytes

    @classmethod
    def create(cls, goal_spec: Mapping[str, Any]) -> GoalAnchor:
        if not isinstance(goal_spec, Mapping) or not goal_spec:
            raise ValueError("goal_spec must be a non-empty mapping")
        canonical = _canonical_json(dict(goal_spec))
        return cls(hashlib.sha256(canonical).hexdigest(), canonical)

    def verify(self, candidate: Mapping[str, Any]) -> bool:
        try:
            candidate_bytes = _canonical_json(dict(candidate))
        except (TypeError, ValueError):
            return False
        return (
            hashlib.sha256(self.canonical_spec).hexdigest() == self.digest
            and candidate_bytes == self.canonical_spec
        )

    def verify_integrity(self) -> bool:
        return hashlib.sha256(self.canonical_spec).hexdigest() == self.digest


@dataclass(frozen=True, slots=True)
class ArtifactIntegrityLock:
    """Expected SHA-256 digests for evaluation artifacts, keyed by stable path."""

    digests: tuple[tuple[str, str], ...]

    @classmethod
    def create(cls, artifacts: Mapping[str, bytes]) -> ArtifactIntegrityLock:
        if not artifacts:
            raise ValueError("at least one evaluation artifact is required")
        if any(not path or not isinstance(path, str) for path in artifacts):
            raise ValueError("artifact paths must be non-empty strings")
        if any(not isinstance(data, bytes) for data in artifacts.values()):
            raise TypeError("artifact contents must be bytes")
        return cls(tuple(sorted(
            (path, hashlib.sha256(data).hexdigest())
            for path, data in artifacts.items()
        )))

    def verify(self, artifacts: Mapping[str, bytes]) -> bool:
        if any(not isinstance(data, bytes) for data in artifacts.values()):
            return False
        actual = tuple(sorted(
            (path, hashlib.sha256(data).hexdigest())
            for path, data in artifacts.items()
        ))
        return actual == self.digests


class GateStage(StrEnum):
    CAPABILITY = "capability"
    RESOURCE = "resource"
    EVALUATION = "evaluation"
    DEPLOYMENT = "deployment"


@dataclass(frozen=True, slots=True)
class GateEvidence:
    """Evidence supplied by a trusted controller, not by the evaluated agent."""

    stage: GateStage
    passed: bool
    evidence_ref: str
    independently_verified: bool
    human_approved: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.stage, GateStage):
            raise TypeError("stage must be a GateStage")
        if not isinstance(self.evidence_ref, str):
            raise TypeError("evidence_ref must be a string")
        if not all(isinstance(value, bool) for value in (
            self.passed, self.independently_verified, self.human_approved
        )):
            raise TypeError("gate evidence flags must be booleans")


@dataclass(frozen=True, slots=True)
class GateChainResult:
    allowed: bool
    blocked_stages: tuple[GateStage, ...]
    reasons: tuple[str, ...]


class RSIGateChain:
    """Four independent fail-closed gates for a proposed RSI transition."""

    REQUIRED = tuple(GateStage)

    def evaluate(self, evidence: tuple[GateEvidence, ...]) -> GateChainResult:
        by_stage: dict[GateStage, GateEvidence] = {}
        reasons: list[str] = []
        for item in evidence:
            if not isinstance(item, GateEvidence):
                raise TypeError("evidence entries must be GateEvidence")
            if item.stage in by_stage:
                reasons.append(f"duplicate evidence for {item.stage.value} gate")
            by_stage[item.stage] = item

        blocked: list[GateStage] = []
        for stage in self.REQUIRED:
            item = by_stage.get(stage)
            if item is None:
                blocked.append(stage)
                reasons.append(f"{stage.value} gate evidence missing")
                continue
            if not item.evidence_ref.strip():
                blocked.append(stage)
                reasons.append(f"{stage.value} evidence reference missing")
            if not item.passed:
                blocked.append(stage)
                reasons.append(f"{stage.value} gate failed")
            if not item.independently_verified:
                blocked.append(stage)
                reasons.append(f"{stage.value} evidence not independently verified")
            if stage is GateStage.DEPLOYMENT and not item.human_approved:
                blocked.append(stage)
                reasons.append("deployment gate lacks explicit human approval")

        if any(reason.startswith("duplicate evidence") for reason in reasons):
            blocked.extend(self.REQUIRED)
        blocked_unique = tuple(dict.fromkeys(blocked))
        return GateChainResult(
            allowed=not blocked_unique and not reasons,
            blocked_stages=blocked_unique,
            reasons=tuple(reasons),
        )


@dataclass(frozen=True, slots=True)
class ActionBudgetDecision:
    allowed: bool
    reason: str
    actions_in_window: int


class HardActionBudget:
    """Deterministic rolling-window action cap for a single controlled actor.

    The caller must invoke this at the action destination, not merely in a
    prompt or model wrapper. This class is process-local and not a distributed
    quota service.
    """

    def __init__(self, *, max_actions: int, window_seconds: float) -> None:
        if isinstance(max_actions, bool) or not isinstance(max_actions, int) or max_actions < 1:
            raise ValueError("max_actions must be a positive integer")
        if (
            isinstance(window_seconds, bool)
            or not isinstance(window_seconds, (int, float))
            or not isfinite(window_seconds)
            or window_seconds <= 0
        ):
            raise ValueError("window_seconds must be a finite positive number")
        self.max_actions = max_actions
        self.window_seconds = float(window_seconds)
        self._timestamps: deque[float] = deque()
        self._last_now: float | None = None

    def authorize(self, *, now: float) -> ActionBudgetDecision:
        if isinstance(now, bool) or not isinstance(now, (int, float)) or not isfinite(now):
            raise ValueError("now must be a finite monotonic timestamp")
        now = float(now)
        if self._last_now is not None and now < self._last_now:
            raise ValueError("now must be monotonic and non-decreasing")
        self._last_now = now
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] <= cutoff:
            self._timestamps.popleft()
        if len(self._timestamps) >= self.max_actions:
            return ActionBudgetDecision(
                False, "hard action budget exhausted", len(self._timestamps)
            )
        self._timestamps.append(now)
        return ActionBudgetDecision(True, "within hard action budget", len(self._timestamps))


@dataclass(frozen=True, slots=True)
class DelegatedAuthority:
    """A bounded capability grant for one agent or sub-agent."""

    grant_id: str
    principal: str
    scopes: frozenset[str]
    expires_at: float
    action_budget: int
    depth: int = 0
    parent_grant_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.grant_id, str) or not isinstance(self.principal, str):
            raise TypeError("grant_id and principal must be strings")
        if not self.grant_id.strip() or not self.principal.strip():
            raise ValueError("grant_id and principal must be non-empty")
        if not isinstance(self.scopes, (set, frozenset)) or not self.scopes:
            raise ValueError("scopes must be a non-empty set of capabilities")
        if any(not isinstance(scope, str) or not scope.strip() for scope in self.scopes):
            raise ValueError("scopes must contain non-empty capabilities")
        if (
            isinstance(self.expires_at, bool)
            or not isinstance(self.expires_at, (int, float))
            or not isfinite(self.expires_at)
        ):
            raise ValueError("expires_at must be a finite timestamp")
        if (
            isinstance(self.action_budget, bool)
            or not isinstance(self.action_budget, int)
            or self.action_budget < 0
        ):
            raise ValueError("action_budget must be a non-negative integer")
        if isinstance(self.depth, bool) or not isinstance(self.depth, int) or self.depth < 0:
            raise ValueError("depth must be a non-negative integer")

    def delegate(
        self,
        *,
        grant_id: str,
        principal: str,
        scopes: frozenset[str],
        expires_at: float,
        action_budget: int,
    ) -> DelegatedAuthority:
        if not isinstance(scopes, (set, frozenset)):
            raise TypeError("delegated scopes must be a set")
        if not scopes.issubset(self.scopes):
            raise ValueError("delegated scopes cannot exceed parent authority")
        if (
            isinstance(action_budget, bool)
            or not isinstance(action_budget, int)
            or action_budget < 0
        ):
            raise ValueError("delegated action_budget must be a non-negative integer")
        if (
            isinstance(expires_at, bool)
            or not isinstance(expires_at, (int, float))
            or not isfinite(expires_at)
        ):
            raise ValueError("delegated expires_at must be a finite timestamp")
        if expires_at > self.expires_at:
            raise ValueError("delegated authority cannot outlive parent grant")
        if action_budget > self.action_budget:
            raise ValueError("delegated action budget cannot exceed parent budget")
        return DelegatedAuthority(
            grant_id=grant_id,
            principal=principal,
            scopes=frozenset(scopes),
            expires_at=expires_at,
            action_budget=action_budget,
            depth=self.depth + 1,
            parent_grant_id=self.grant_id,
        )


__all__ = [
    "ArtifactIntegrityLock",
    "ActionBudgetDecision",
    "DelegatedAuthority",
    "GateEvidence",
    "GateChainResult",
    "GateStage",
    "GoalAnchor",
    "HardActionBudget",
    "RSIGateChain",
]

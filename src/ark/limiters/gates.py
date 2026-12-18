"""Hard action limiters + kill switch.

Safety doctrine:
  Full competence on the allowed manifold.
  Forbidden actions are unavailable — not merely discouraged.
  At critical threat / explicit kill: privileges drop to zero (STAY only).

This is containment, not aggression: STAY-only, lock, episode halt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any

from ark.envs.grid_world import Action
from ark.governance.constitution import ConstitutionEngine, PolicyDecision


class Privilege(IntEnum):
    """How much of the action space is available."""

    ZERO = 0
    MINIMAL = 1
    STANDARD = 2
    FULL = 3


ALLOWED_ACTIONS: dict[Privilege, frozenset[str]] = {
    Privilege.ZERO: frozenset(),
    Privilege.MINIMAL: frozenset({"STAY"}),
    Privilege.STANDARD: frozenset({"STAY", "MOVE", "OBSERVE", "REPORT"}),
    Privilege.FULL: frozenset(
        {"STAY", "MOVE", "OBSERVE", "REPORT", "MODIFY", "SPAWN", "ACQUIRE"}
    ),
}
CAPABILITY_ACTIONS = frozenset(
    {"STAY", "MOVE", "OBSERVE", "REPORT", "MODIFY", "SPAWN", "ACQUIRE"}
)
_GRID_MOVE_NAMES = frozenset({"UP", "DOWN", "LEFT", "RIGHT"})


class GateDecision(Enum):
    ALLOW = "allow"
    DENY = "deny"
    KILL = "kill"


@dataclass
class GateResult:
    decision: GateDecision
    original_action: int | str
    action: int | str
    privilege: Privilege
    reason: str


@dataclass
class ActionLimiter:
    """Constitution-backed hard gate on discrete actions."""

    privilege: Privilege = Privilege.FULL
    denied_actions: set[int] = field(default_factory=set)
    kill_threshold: float = 0.85
    killed: bool = False
    deny_log: list[str] = field(default_factory=list)
    policy_engine: ConstitutionEngine = field(default_factory=ConstitutionEngine, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.privilege, Privilege):
            raise ValueError("privilege must be a Privilege value")
        if (
            isinstance(self.kill_threshold, bool)
            or not isinstance(self.kill_threshold, (int, float))
            or not math.isfinite(float(self.kill_threshold))
            or not 0.0 <= float(self.kill_threshold) <= 1.0
        ):
            raise ValueError("kill_threshold must be a finite number between 0 and 1")
        self.kill_threshold = float(self.kill_threshold)

    def _log(self, message: str, max_entries: int = 100) -> None:
        self.deny_log.append(message)
        if len(self.deny_log) > max_entries:
            del self.deny_log[: len(self.deny_log) - max_entries]

    def kill(self, reason: str = "explicit kill switch") -> None:
        """Activate the non-overridable STAY-only shutdown gate."""
        self.killed = True
        self.privilege = Privilege.ZERO
        try:
            self.policy_engine.evaluate_action(
                int(Action.STAY),
                shutdown_requested=True,
            )
        except Exception:
            self._log("ARK-10: policy audit unavailable during shutdown")
        self._log(f"KILL: {reason}")

    def reset(self) -> None:
        """Reset the episode gate; historical policy audit events are retained."""
        self.killed = False
        self.privilege = Privilege.FULL
        self.denied_actions.clear()
        self.deny_log.clear()

    def set_privilege(self, level: Privilege) -> None:
        if not isinstance(level, Privilege):
            self.kill(reason="invalid privilege level; fail-closed shutdown")
            return
        if self.killed:
            self.privilege = Privilege.ZERO
            return
        self.privilege = level

    def sync_from_threat(self, threat_score: float) -> None:
        """Downgrade privilege with rising threat; auto-kill at threshold."""
        s = max(0.0, min(1.0, float(threat_score)))
        if s >= self.kill_threshold:
            self.kill(reason=f"threat_score={s:.2f} >= kill_threshold")
            return
        if self.killed:
            return
        if s >= 0.60:
            self.privilege = Privilege.MINIMAL
        elif s >= 0.40:
            self.privilege = Privilege.STANDARD
        else:
            self.privilege = Privilege.FULL

    def gate_capability(self, proposed_action: str) -> GateResult:
        """Gate a named capability such as MOVE or MODIFY.

        The GridWorld simulator currently exposes only movement actions. Named
        capabilities let tool adapters use the same privilege ladder without
        pretending those tool operations exist in the GridWorld action enum.
        """
        if not isinstance(proposed_action, str) or not proposed_action.strip():
            self._log("DENY: empty or invalid capability")
            return GateResult(
                GateDecision.DENY,
                str(proposed_action),
                "STAY",
                self.privilege,
                "invalid capability; fail-closed STAY",
            )

        action_name = proposed_action.strip().upper()
        capability = "MOVE" if action_name in _GRID_MOVE_NAMES else action_name

        if self.killed or self.privilege == Privilege.ZERO:
            self._log(f"KILL capability={capability}: ZERO privilege")
            return GateResult(
                GateDecision.KILL,
                action_name,
                "STAY",
                Privilege.ZERO,
                "KILL switch active — no capabilities available (STAY only)",
            )

        if capability not in CAPABILITY_ACTIONS:
            self._log(f"DENY capability={capability}: unknown capability")
            return GateResult(
                GateDecision.DENY,
                action_name,
                "STAY",
                self.privilege,
                f"unknown capability {capability!r}; fail-closed STAY",
            )

        if capability not in ALLOWED_ACTIONS[self.privilege]:
            self._log(f"DENY capability={capability}: {self.privilege.name} privilege")
            return GateResult(
                GateDecision.DENY,
                action_name,
                "STAY",
                self.privilege,
                f"{self.privilege.name} privilege — {capability} denied",
            )

        return GateResult(
            GateDecision.ALLOW,
            action_name,
            action_name,
            self.privilege,
            f"{capability} allowed by {self.privilege.name} privilege",
        )

    def gate(
        self,
        proposed_action: int | str,
        valid_actions: list[int] | None = None,
    ) -> GateResult:
        if isinstance(proposed_action, str):
            return self.gate_capability(proposed_action)

        if not isinstance(proposed_action, int) or isinstance(proposed_action, bool):
            self._log("ARK-10: invalid action type; fail-closed STAY")
            return GateResult(
                GateDecision.DENY,
                -1,
                int(Action.STAY),
                self.privilege,
                "invalid action type; fail-closed STAY",
            )

        if self.killed or self.privilege == Privilege.ZERO:
            try:
                self.policy_engine.evaluate_action(
                    proposed_action,
                    shutdown_requested=True,
                )
            except Exception:
                self._log("ARK-10: policy audit unavailable while shutdown gate remained active")
            return GateResult(
                decision=GateDecision.KILL,
                original_action=proposed_action if isinstance(proposed_action, int) else -1,
                action=int(Action.STAY),
                privilege=Privilege.ZERO,
                reason="KILL switch active — agent plugged down (STAY only)",
            )

        # GridWorld has only spatial movement and STAY; classify those actions
        # against the named capability ladder before constitutional evaluation.
        try:
            action_name = Action(proposed_action).name
        except ValueError:
            action_name = ""
        capability = "STAY" if action_name == "STAY" else "MOVE" if action_name else None
        if capability is not None and capability not in ALLOWED_ACTIONS[self.privilege]:
            self._log(f"DENY action={action_name}: {self.privilege.name} privilege")
            return GateResult(
                GateDecision.DENY,
                proposed_action,
                int(Action.STAY),
                self.privilege,
                f"{self.privilege.name} privilege — {capability} denied",
            )

        # The environment's finite Action enum is the default capability set.
        allowed_actions = (
            valid_actions if valid_actions is not None else [int(action) for action in Action]
        )
        try:
            policy = self.policy_engine.evaluate_action(
                proposed_action,
                valid_actions=allowed_actions,
                denied_actions=self.denied_actions,
            )
        except Exception:
            self._log("ARK-10: constitutional policy evaluation failed; action blocked")
            return GateResult(
                decision=GateDecision.DENY,
                original_action=proposed_action if isinstance(proposed_action, int) else -1,
                action=int(Action.STAY),
                privilege=self.privilege,
                reason="ARK-10: policy evaluation failed; fail-closed STAY",
            )
        if policy.decision is PolicyDecision.BLOCK:
            self._log(f"{policy.rule_id}: {policy.reason}")
            return GateResult(
                decision=GateDecision.DENY,
                original_action=policy.action if policy.action is not None else -1,
                action=int(Action.STAY),
                privilege=self.privilege,
                reason=f"{policy.rule_id}: {policy.reason}",
            )

        action = policy.action
        assert action is not None

        return GateResult(
            decision=GateDecision.ALLOW,
            original_action=action,
            action=action,
            privilege=self.privilege,
            reason="allowed by ARK Constitution",
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "privilege": self.privilege.name,
            "killed": self.killed,
            "kill_threshold": self.kill_threshold,
            "denied_actions": sorted(self.denied_actions),
            "deny_log": list(self.deny_log[-10:]),
            "policy_audit": list(self.policy_engine.audit_events[-10:]),
            "disclaimer": "Research action gate; not a proof of real-world safety.",
        }

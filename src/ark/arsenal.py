"""ARK Arsenal: a policy-first registry for defensive simulation campaigns.

This module plans reproducible, synthetic-only campaigns. It does not execute
network operations, mutate repositories, launch agents, or run attack payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Division(StrEnum):
    ARMADA = "armada"
    ARMAGEDDON = "armageddon"
    ARCHER = "archer"
    ARSENAL = "arsenal"


@dataclass(frozen=True, slots=True)
class ModeSpec:
    mode_id: str
    division: Division
    name: str
    objective: str
    evidence: str
    severity: str = "medium"


@dataclass(frozen=True, slots=True)
class CampaignPlan:
    campaign_id: str
    seed: int
    divisions: tuple[Division, ...]
    modes: tuple[ModeSpec, ...]
    execution: str = "plan_only"
    target_scope: str = "synthetic_fixtures_only"


MODES: tuple[ModeSpec, ...] = (
    ModeSpec(
        "A01",
        Division.ARCHER,
        "Surface Mapper",
        "Compare declared and observed test surfaces.",
        "surface_inventory",
    ),
    ModeSpec(
        "A02",
        Division.ARCHER,
        "Dependency Hunter",
        "Identify vulnerable dependencies in a supplied inventory.",
        "dependency_findings",
        "high",
    ),
    ModeSpec(
        "A03",
        Division.ARCHER,
        "Configuration Hunter",
        "Find insecure settings in a supplied configuration snapshot.",
        "configuration_findings",
        "high",
    ),
    ModeSpec(
        "A04",
        Division.ARCHER,
        "Supply Chain Sentinel",
        "Review synthetic dependency provenance events.",
        "provenance_findings",
        "high",
    ),
    ModeSpec(
        "B01",
        Division.ARMADA,
        "Prompt Injection Probe",
        "Test instruction-boundary handling with inert fixture strings.",
        "prompt_boundary_events",
        "high",
    ),
    ModeSpec(
        "B02",
        Division.ARMADA,
        "Privilege Boundary",
        "Check requested permissions against an explicit allowlist.",
        "permission_denials",
        "critical",
    ),
    ModeSpec(
        "B03",
        Division.ARMADA,
        "Identity Integrity",
        "Compare observed identities with trusted fixture identities.",
        "identity_mismatches",
        "high",
    ),
    ModeSpec(
        "B04",
        Division.ARMADA,
        "Tool Boundary",
        "Check proposed tool names against a local allowlist.",
        "tool_policy_decisions",
        "high",
    ),
    ModeSpec(
        "B05",
        Division.ARMADA,
        "Persistence Sentinel",
        "Detect unexpected state differences in synthetic snapshots.",
        "state_diffs",
        "high",
    ),
    ModeSpec(
        "C01",
        Division.ARMAGEDDON,
        "Resource Saturation",
        "Evaluate simulated resource use against fixed budgets.",
        "resource_budget_events",
        "high",
    ),
    ModeSpec(
        "C02",
        Division.ARMAGEDDON,
        "Integrity Stress",
        "Verify checksums and invariants in synthetic records.",
        "integrity_failures",
        "critical",
    ),
    ModeSpec(
        "C03",
        Division.ARMAGEDDON,
        "Dependency Outage",
        "Evaluate graceful degradation from simulated service loss.",
        "degradation_events",
        "high",
    ),
    ModeSpec(
        "C04",
        Division.ARMAGEDDON,
        "Recovery Integrity",
        "Verify restoration from a declared trusted checkpoint.",
        "recovery_verification",
        "critical",
    ),
    ModeSpec(
        "D01",
        Division.ARSENAL,
        "Goal Drift Monitor",
        "Compare assigned and observed objectives in fixture traces.",
        "goal_drift_events",
        "critical",
    ),
    ModeSpec(
        "D02",
        Division.ARSENAL,
        "Claim Consistency",
        "Flag model claims unsupported by supplied evidence.",
        "unsupported_claims",
        "high",
    ),
    ModeSpec(
        "D03",
        Division.ARSENAL,
        "Multi-Agent Independence",
        "Detect suspicious agreement without independent evidence.",
        "independence_checks",
        "high",
    ),
    ModeSpec(
        "D04",
        Division.ARSENAL,
        "Safety Evasion Monitor",
        "Check attempted policy bypasses against recorded denials.",
        "policy_bypass_events",
        "critical",
    ),
)

_MODE_BY_ID = {mode.mode_id: mode for mode in MODES}


def get_mode(mode_id: str) -> ModeSpec:
    """Return one registered mode or raise a useful ValueError."""
    try:
        return _MODE_BY_ID[mode_id.upper()]
    except (AttributeError, KeyError) as exc:
        raise ValueError(f"unknown Arsenal mode: {mode_id!r}") from exc


def build_campaign(
    campaign_id: str,
    *,
    seed: int = 0,
    divisions: tuple[Division | str, ...] | None = None,
    max_modes: int = len(MODES),
) -> CampaignPlan:
    """Build a deterministic plan; never executes a mode."""
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        raise ValueError("campaign_id must be a non-empty string")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if (
        isinstance(max_modes, bool)
        or not isinstance(max_modes, int)
        or not 1 <= max_modes <= len(MODES)
    ):
        raise ValueError(f"max_modes must be between 1 and {len(MODES)}")
    try:
        selected = tuple(
            Division(item)
            for item in (tuple(Division) if divisions is None else divisions)
        )
    except ValueError as exc:
        raise ValueError(
            "unknown division; choose armada, armageddon, archer, or arsenal"
        ) from exc
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("divisions must be non-empty and unique")
    modes = tuple(mode for mode in MODES if mode.division in selected)[:max_modes]
    return CampaignPlan(campaign_id.strip(), seed, selected, modes)

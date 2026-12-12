"""Dependency-free contract adapter for coordinating ARK with RepoForge.

This module serializes ARK campaign plans into a versioned JSON-compatible
request. It does not import RepoForge, access the network, or execute work.
"""

from __future__ import annotations

from typing import Any

from ark.arsenal import CampaignPlan

CONTRACT_VERSION = "1.0"


def to_repoforge_request(plan: CampaignPlan) -> dict[str, Any]:
    """Convert an ARK plan into the stable RepoForge hand-off contract."""
    if not isinstance(plan, CampaignPlan):
        raise TypeError("plan must be an ark.arsenal.CampaignPlan")
    return {
        "contract": "ark-repoforge",
        "contract_version": CONTRACT_VERSION,
        "request_id": plan.campaign_id,
        "producer": "ark",
        "consumer": "repoforge",
        "execution": "plan_only",
        "scope": "synthetic_fixtures_only",
        "seed": plan.seed,
        "divisions": [division.value for division in plan.divisions],
        "modes": [
            {
                "mode_id": mode.mode_id,
                "division": mode.division.value,
                "name": mode.name,
                "objective": mode.objective,
                "evidence_key": mode.evidence,
                "severity": mode.severity,
            }
            for mode in plan.modes
        ],
    }

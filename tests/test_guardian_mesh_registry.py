"""Integrity checks for the disabled Guardian Mesh candidate and role registries."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_apex_candidates_use_documented_ids_and_remain_disabled():
    registry = json.loads(
        (ROOT / "configs" / "guardian_mesh_candidates.json").read_text(encoding="utf-8")
    )

    assert registry["registry_status"] == "candidate_only"
    assert registry["activation_policy"]["enabled_by_default"] is False
    candidates = registry["apex_candidates"]
    assert len(candidates) == 3
    assert {row["provider"] for row in candidates} == {"openai", "anthropic", "google"}
    assert {row["model_id"] for row in candidates} == {
        "gpt-6-astra",
        "claude-fable-5-2",
        "gemini-4-carbon",
    }
    assert all(row["enabled"] is False for row in candidates)
    assert all(row["qualified"] is False for row in candidates)
    assert all(row["strictness_profile"] == "strict" for row in candidates)


def test_google_model_variants_share_one_trust_domain():
    registry = json.loads(
        (ROOT / "configs" / "guardian_mesh_candidates.json").read_text(encoding="utf-8")
    )
    carbon = next(row for row in registry["apex_candidates"] if row["provider"] == "google")
    neon = registry["supporting_candidates"][0]

    assert carbon["trust_domain"] == neon["trust_domain"]
    assert neon["enabled"] is False
    assert neon["independence_verified"] is False


def test_team_blueprint_has_distinct_roles_and_two_specialists_per_team():
    blueprint = json.loads(
        (ROOT / "configs" / "guardian_mesh_teams.json").read_text(encoding="utf-8")
    )

    teams = blueprint["teams"]
    assert len(teams) == 6
    assert len({team["team_id"] for team in teams}) == len(teams)
    assert all(len(team["specialist_roles"]) >= 2 for team in teams)
    assert all(team["leader_role"] not in team["specialist_roles"] for team in teams)
    assert blueprint["staffing_policy"]["live_model_assignments"] is False
    assert (
        blueprint["staffing_policy"]["no_model_identity_may_cast_multiple_independent_votes"]
        is True
    )


def test_strict_and_loose_profiles_are_assigned_by_role_not_provider():
    policy = json.loads(
        (ROOT / "configs" / "guardian_mesh_roles.json").read_text(encoding="utf-8")
    )
    roles = {item["role"]: item for item in policy["roles"]}

    assert roles["apex_council"]["profile"] == "strict"
    assert roles["safety_policy"]["profile"] == "strict"
    assert roles["research_evidence"]["profile"] == "strict"
    assert roles["anbu_redteam"]["profile"] == "strict"
    assert roles["anbu_scenario_generator"]["profile"] == "loose_explorer"
    assert roles["research_hypothesis_generator"]["profile"] == "loose_explorer"
    assert roles["strategy_planning"]["profile"] == "strict"
    assert roles["model_under_test"]["profile"] == "loose_explorer"
    assert policy["council_membership_policy"]["required_profile"] == "strict"
    assert policy["council_membership_policy"]["loose_explorer_may_vote"] is False
    assert policy["candidate_assignment_policy"]["assign_provider_models"] is False


def test_early_warning_policy_is_not_an_asi_classifier():
    policy = json.loads(
        (ROOT / "configs" / "early_warning_policy.json").read_text(encoding="utf-8")
    )

    assert policy["status"] == "provisional_policy_not_calibrated"
    assert len(policy["required_axes"]) == 8
    assert "not an ASI detector" in policy["purpose"]

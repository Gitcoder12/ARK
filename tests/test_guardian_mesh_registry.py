"""Integrity checks for the disabled Guardian Mesh candidate and team registries."""

from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1]


def test_apex_candidates_are_disabled_and_from_distinct_providers():
    registry = json.loads(
        (ROOT / "configs" / "guardian_mesh_candidates.json").read_text(encoding="utf-8")
    )

    assert registry["registry_status"] == "candidate_only"
    assert registry["activation_policy"]["enabled_by_default"] is False
    candidates = registry["apex_candidates"]
    assert len(candidates) == 3
    assert {row["provider"] for row in candidates} == {"openai", "anthropic", "google"}
    assert len({row["model_id"] for row in candidates}) == 3
    assert all(row["enabled"] is False for row in candidates)
    assert all(row["qualified"] is False for row in candidates)
    assert all(row["independence_verified"] is False for row in candidates)


def test_supporting_google_model_is_not_counted_as_an_independent_vote():
    registry = json.loads(
        (ROOT / "configs" / "guardian_mesh_candidates.json").read_text(encoding="utf-8")
    )
    apex_google = next(
        row for row in registry["apex_candidates"] if row["provider"] == "google"
    )
    neon = registry["supporting_candidates"][0]

    assert apex_google["trust_domain"] == neon["trust_domain"]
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

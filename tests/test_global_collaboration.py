"""Tests for the ARK GLOBAL federated collaboration MVP."""

from __future__ import annotations

import pytest

from ark.global_collaboration import (
    CommitmentKind,
    DataTier,
    GlobalError,
    GlobalRegistry,
    MembershipStatus,
    OrganizationKind,
    ProjectStatus,
    Role,
)


@pytest.fixture
def setup_registry():
    registry = GlobalRegistry()
    india = registry.register_organization(
        "Example Institute India", OrganizationKind.UNIVERSITY,
        actor_id="bootstrap", now=1, jurisdictions=["IN"],
    )
    japan = registry.register_organization(
        "Example Safety Lab Japan", OrganizationKind.RESEARCH_LAB,
        actor_id="bootstrap", now=1, jurisdictions=["JP"],
    )
    team_india = registry.register_team(
        "Alignment Team India", [india.organization_id],
        lead_person_id="person-1", steward_id="steward-1",
        actor_id="person-1", now=2,
    )
    team_japan = registry.register_team(
        "Evaluation Team Japan", [japan.organization_id],
        lead_person_id="person-2", steward_id="steward-2",
        actor_id="person-2", now=2,
    )
    project = registry.create_project(
        "Cross-border model evaluation",
        "Can independent teams reproduce agent safety evaluations?",
        india.organization_id,
        [japan.organization_id],
        [team_india.team_id, team_japan.team_id],
        steward_id="project-steward",
        actor_id="person-1", now=3,
        data_tier=DataTier.CONSORTIUM,
    )
    return registry, india, japan, team_india, team_japan, project


def test_project_can_coordinate_teams_from_multiple_organizations(setup_registry):
    registry, india, japan, team_india, team_japan, project = setup_registry

    assert set(project.organization_ids) == {india.organization_id, japan.organization_id}
    assert set(project.team_ids) == {team_india.team_id, team_japan.team_id}
    assert registry.verify_audit_chain()


def test_membership_requires_invited_person_acceptance(setup_registry):
    registry, _, _, team_india, _, project = setup_registry
    invitation = registry.invite_member(
        "person-3", team_india.team_id, project.project_id, Role.CONTRIBUTOR,
        invited_by="team-lead", actor_id="team-lead", now=4, expires_at=10,
    )
    assert invitation.status is MembershipStatus.PENDING

    with pytest.raises(GlobalError, match="only the invited person"):
        registry.accept_membership(invitation.membership_id, person_id="person-4", now=5)

    accepted = registry.accept_membership(invitation.membership_id, person_id="person-3", now=5)
    assert accepted.status is MembershipStatus.ACTIVE
    assert accepted.accepted_at == 5


def test_expired_membership_invitation_cannot_be_accepted(setup_registry):
    registry, _, _, team_india, _, project = setup_registry
    invitation = registry.invite_member(
        "person-3", team_india.team_id, project.project_id, Role.OBSERVER,
        invited_by="lead", actor_id="lead", now=4, expires_at=5,
    )
    with pytest.raises(GlobalError, match="expired"):
        registry.accept_membership(invitation.membership_id, person_id="person-3", now=5)


def test_project_status_transitions_are_validated(setup_registry):
    registry, _, _, _, _, project = setup_registry
    active = registry.set_project_status(project.project_id, ProjectStatus.ACTIVE, actor_id="lead", now=4)
    assert active.status is ProjectStatus.ACTIVE
    paused = registry.set_project_status(project.project_id, ProjectStatus.PAUSED, actor_id="lead", now=5)
    assert paused.status is ProjectStatus.PAUSED
    resumed = registry.set_project_status(project.project_id, ProjectStatus.ACTIVE, actor_id="lead", now=6)
    assert resumed.status is ProjectStatus.ACTIVE
    with pytest.raises(GlobalError, match="invalid project transition"):
        registry.set_project_status(project.project_id, ProjectStatus.PROPOSED, actor_id="lead", now=7)


def test_work_package_and_version_pinned_experiment_manifest(setup_registry):
    registry, india, _, team_india, _, project = setup_registry
    package = registry.create_work_package(
        project.project_id, "Build reproducible benchmark", team_india.team_id,
        ["Benchmark protocol", "Reproduction report"], actor_id="lead", now=4,
    )
    model = registry.register_model(
        project.project_id, "local-provider", "research-model", "sha256:revision-001",
        india.organization_id, actor_id="lead", now=5, region="IN",
    )
    manifest = registry.record_experiment(
        project.project_id, package.work_package_id, "a" * 40,
        model.registration_id, "protocol-v1", [11, 22, 33], "b" * 64,
        actor_id="operator", now=6,
    )
    assert manifest.model_registration_id == model.registration_id
    assert manifest.seeds == (11, 22, 33)
    assert manifest.repository_commit == "a" * 40


def test_model_provider_must_be_a_project_participant(setup_registry):
    registry, _, _, _, _, project = setup_registry
    outsider = registry.register_organization(
        "Outside Organization", OrganizationKind.COMPANY, actor_id="bootstrap", now=4,
    )
    with pytest.raises(GlobalError, match="must participate"):
        registry.register_model(
            project.project_id, "provider", "model", "rev-1",
            outsider.organization_id, actor_id="lead", now=5,
        )


def test_restricted_project_cannot_publish_experiment_as_public():
    registry = GlobalRegistry()
    org = registry.register_organization(
        "Restricted Institute", OrganizationKind.RESEARCH_LAB, actor_id="bootstrap", now=1,
    )
    team = registry.register_team(
        "Restricted Team", [org.organization_id], lead_person_id="p1",
        steward_id="s1", actor_id="p1", now=2,
    )
    project = registry.create_project(
        "Sensitive evaluation", "Test local evaluation", org.organization_id,
        [], [team.team_id], steward_id="s1", actor_id="p1", now=3,
        data_tier=DataTier.RESTRICTED,
    )
    package = registry.create_work_package(
        project.project_id, "Local run", team.team_id, ["Report"], actor_id="p1", now=4,
    )
    model = registry.register_model(
        project.project_id, "local", "model", "rev-1", org.organization_id,
        actor_id="p1", now=5,
    )
    with pytest.raises(GlobalError, match="less restrictive"):
        registry.record_experiment(
            project.project_id, package.work_package_id, "c" * 40,
            model.registration_id, "v1", [1], "d" * 64,
            actor_id="p1", now=6, data_tier=DataTier.PUBLIC,
        )


def test_resource_commitment_requires_two_independent_approvers(setup_registry):
    registry, india, _, _, _, project = setup_registry
    with pytest.raises(GlobalError, match="two distinct approvers"):
        registry.record_commitment(
            project.project_id, india.organization_id, CommitmentKind.CASH_GRANT,
            "Research grant", 1, "grant", "2027", actor_id="submitter",
            approvers=["approver-1"], now=4, currency="INR", amount=100000,
        )
    commitment = registry.record_commitment(
        project.project_id, india.organization_id, CommitmentKind.COMPUTE,
        "GPU allocation", 500, "GPU-hours", "Q1-2027", actor_id="submitter",
        approvers=["finance-approver", "research-approver"], now=5,
        restrictions="Use only for approved evaluation work",
    )
    assert commitment.amount is None
    assert commitment.currency is None
    assert len(commitment.approved_by) == 2


def test_budget_currency_and_amount_must_be_consistent(setup_registry):
    registry, india, _, _, _, project = setup_registry
    with pytest.raises(GlobalError, match="supplied together"):
        registry.record_commitment(
            project.project_id, india.organization_id, CommitmentKind.CASH_GRANT,
            "Grant", 1, "grant", "2027", actor_id="submitter",
            approvers=["a", "b"], now=4, currency="USD",
        )


def test_unknown_team_cannot_join_project_and_audit_is_verifiable(setup_registry):
    registry, _, _, _, _, project = setup_registry
    with pytest.raises(GlobalError, match="unknown team"):
        registry.create_project(
            "Invalid project", "Question", project.owner_organization_id, [],
            ["missing-team"], steward_id="s", actor_id="p", now=4,
        )
    assert registry.verify_audit_chain()
    assert len(registry.audit_events) >= 5

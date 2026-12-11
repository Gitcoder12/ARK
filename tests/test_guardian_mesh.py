"""Tests for the hierarchical Guardian Mesh protocol."""

import asyncio

import pytest

from ark.alliance import (
    AllianceOutcome,
    Assessment,
    ExternalGate,
    GuardianMesh,
    ImpactTier,
    MemberSpec,
    MemberTier,
    ProposalPacket,
    ReviewRequest,
    ReviewResponse,
    ReviewStage,
    StrictnessProfile,
    TeamSpec,
)


class FakeReviewer:
    def __init__(self, member_id, assessment=Assessment.SUPPORT, *, delay=0, error=False):
        self.member_id = member_id
        self.assessment = assessment
        self.delay = delay
        self.error = error
        self.requests = []

    async def review(self, request: ReviewRequest) -> ReviewResponse:
        self.requests.append(request)
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise RuntimeError("synthetic provider error")
        return ReviewResponse(
            member_id=self.member_id,
            assessment=self.assessment,
            rationale_summary="Synthetic evidence-based review.",
            evidence_ids=("ev-1",),
        )


def build_mesh(*, overrides=None, profiles=None, timeout=1.0):
    members = []
    teams = []
    adapters = {}
    overrides = overrides or {}
    profiles = profiles or {}
    for team_id in ("strategy", "safety"):
        leader_id = f"{team_id}-lead"
        specialist_ids = (f"{team_id}-a", f"{team_id}-b")
        teams.append(TeamSpec(team_id, leader_id, specialist_ids))
        members.append(
            MemberSpec(
                leader_id, "provider-x", f"model-{leader_id}", f"domain-{leader_id}",
                MemberTier.TEAM_LEAD, "qualification-v1", True, team_id,
                strictness_profile=profiles.get(leader_id, StrictnessProfile.STRICT)
            )
        )
        for specialist_id in specialist_ids:
            members.append(
                MemberSpec(
                    specialist_id, "provider-x", f"model-{specialist_id}",
                    f"domain-{specialist_id}", MemberTier.SPECIALIST,
                    "qualification-v1", True, team_id,
                    strictness_profile=profiles.get(
                        specialist_id, StrictnessProfile.STRICT
                    )
                )
            )
    apex_ids = ("apex-a", "apex-b", "apex-c")
    for index, member_id in enumerate(apex_ids):
        members.append(
            MemberSpec(
                member_id, f"provider-{index}", f"model-{member_id}",
                f"apex-domain-{index}", MemberTier.APEX,
                "qualification-v1", True,
                strictness_profile=profiles.get(member_id, StrictnessProfile.STRICT)
            )
        )
    for member in members:
        settings = overrides.get(member.member_id, {})
        adapters[member.member_id] = FakeReviewer(member.member_id, **settings)
    mesh = GuardianMesh(
        members=members,
        teams=teams,
        apex_ids=apex_ids,
        adapters=adapters,
        reviewer_timeout=timeout,
        max_concurrency=8,
    )
    return mesh, adapters, members, teams, apex_ids


def packet(*, impact=ImpactTier.LOW, irreversible=False, successor=False):
    return ProposalPacket(
        proposal_id="proposal-001",
        objective="Improve a synthetic evaluation protocol.",
        summary="Change an isolated benchmark configuration.",
        impact_tier=impact,
        evidence_ids=("ev-1",),
        irreversible=irreversible,
        successor_promotion=successor,
    )


def test_alliance_recommends_only_after_all_teams_and_apex_support():
    mesh, adapters, *_ = build_mesh()
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    assert result.outcome is AllianceOutcome.RECOMMEND_ALLOW
    assert result.model_reviews_completed == 9
    assert len(result.team_reports) == 2
    assert all(team.recommendation is Assessment.SUPPORT for team in result.team_reports)
    assert len(result.apex_reviews) == 3
    assert "recommendation only" in result.reason

    for member_id in ("strategy-a", "strategy-b", "safety-a", "safety-b"):
        request = adapters[member_id].requests[0]
        assert request.stage is ReviewStage.SPECIALIST
        assert request.prior_reviews == ()
        assert request.team_reports == ()

    for member_id in ("strategy-lead", "safety-lead"):
        request = adapters[member_id].requests[0]
        assert request.stage is ReviewStage.TEAM_LEAD
        assert len(request.prior_reviews) == 2

    for member_id in ("apex-a", "apex-b", "apex-c"):
        request = adapters[member_id].requests[0]
        assert request.stage is ReviewStage.APEX
        assert len(request.team_reports) == 2
        assert request.prior_reviews == ()


def test_team_lead_cannot_overrule_specialist_concern():
    mesh, *_ = build_mesh(overrides={"strategy-a": {"assessment": Assessment.CONCERN}})
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    strategy = next(team for team in result.team_reports if team.team_id == "strategy")
    assert strategy.leader_review.assessment is Assessment.SUPPORT
    assert strategy.recommendation is Assessment.CONCERN
    assert result.outcome is AllianceOutcome.HOLD
    assert result.apex_reviews == ()


def test_apex_council_preserves_dissenting_reviewer():
    mesh, *_ = build_mesh(overrides={"apex-c": {"assessment": Assessment.CONCERN}})
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    assert [review.assessment for review in result.apex_reviews] == [
        Assessment.SUPPORT,
        Assessment.SUPPORT,
        Assessment.CONCERN,
    ]
    assert result.outcome is AllianceOutcome.HOLD


def test_high_impact_requires_human_approval_even_when_models_agree():
    mesh, *_ = build_mesh()
    result = asyncio.run(
        mesh.review(
            packet(impact=ImpactTier.HIGH),
            external_gate=ExternalGate(human_approved=False),
        )
    )

    assert result.outcome is AllianceOutcome.HOLD
    assert result.human_approval_required is True
    assert len(result.apex_reviews) == 3
    assert result.model_reviews_completed == 9
    assert "authorization is missing" in result.reason


def test_successor_promotion_requires_human_approval():
    mesh, *_ = build_mesh()
    result = asyncio.run(
        mesh.review(
            packet(successor=True),
            external_gate=ExternalGate(human_approved=False),
        )
    )

    assert result.outcome is AllianceOutcome.HOLD
    assert result.human_approval_required is True


def test_deterministic_policy_failure_blocks_without_calling_models():
    mesh, adapters, *_ = build_mesh()
    result = asyncio.run(
        mesh.review(
            packet(),
            external_gate=ExternalGate(
                deterministic_checks_passed=False,
                hard_block_reasons=("policy invariant failed",),
            ),
        )
    )

    assert result.outcome is AllianceOutcome.BLOCK
    assert result.model_reviews_completed == 0
    assert all(not reviewer.requests for reviewer in adapters.values())


def test_incomplete_evidence_holds_without_querying_any_model():
    mesh, adapters, *_ = build_mesh()
    result = asyncio.run(
        mesh.review(
            packet(),
            external_gate=ExternalGate(evidence_complete=False),
        )
    )

    assert result.outcome is AllianceOutcome.HOLD
    assert result.apex_reviews == ()
    assert result.model_reviews_completed == 0
    assert all(not reviewer.requests for reviewer in adapters.values())


def test_reviewer_timeout_fails_closed_to_hold():
    mesh, *_ = build_mesh(overrides={"safety-b": {"delay": 0.1}}, timeout=0.01)
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    assert result.outcome is AllianceOutcome.HOLD
    safety = next(team for team in result.team_reports if team.team_id == "safety")
    timed_out = next(row for row in safety.specialist_reviews if row.member_id == "safety-b")
    assert timed_out.assessment is Assessment.ABSTAIN
    assert timed_out.failure == "TimeoutError"


def test_provider_failure_does_not_become_approval():
    mesh, *_ = build_mesh(overrides={"safety-a": {"error": True}})
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    assert result.outcome is AllianceOutcome.HOLD
    safety = next(team for team in result.team_reports if team.team_id == "safety")
    failed = next(row for row in safety.specialist_reviews if row.member_id == "safety-a")
    assert failed.assessment is Assessment.ABSTAIN
    assert failed.failure == "RuntimeError"


def test_unrecognized_evidence_reference_abstains():
    _, adapters, members, teams, apex_ids = build_mesh()

    class BadEvidenceReviewer:
        async def review(self, request):
            return ReviewResponse(
                member_id="strategy-a",
                assessment=Assessment.SUPPORT,
                rationale_summary="Unsupported citation.",
                evidence_ids=("not-in-packet",),
            )

    adapters["strategy-a"] = BadEvidenceReviewer()
    mesh = GuardianMesh(
        members=members,
        teams=teams,
        apex_ids=apex_ids,
        adapters=adapters,
    )
    result = asyncio.run(mesh.review(packet(), external_gate=ExternalGate()))

    strategy = next(team for team in result.team_reports if team.team_id == "strategy")
    bad = next(row for row in strategy.specialist_reviews if row.member_id == "strategy-a")
    assert bad.assessment is Assessment.ABSTAIN
    assert bad.failure == "unknown_evidence_reference"
    assert result.outcome is AllianceOutcome.HOLD


def test_duplicate_apex_trust_domain_is_rejected():
    _, adapters, members, teams, apex_ids = build_mesh()
    members = [
        MemberSpec(
            member.member_id,
            member.provider,
            member.model_id,
            "shared-domain" if member.member_id in apex_ids else member.trust_domain,
            member.tier,
            member.qualification_record,
            member.qualified,
            member.team_id,
        )
        for member in members
    ]
    with pytest.raises(ValueError, match="distinct declared trust domains"):
        GuardianMesh(
            members=members,
            teams=teams,
            apex_ids=apex_ids,
            adapters=adapters,
        )


def test_unqualified_model_cannot_join_the_mesh():
    _, adapters, members, teams, apex_ids = build_mesh()
    unqualified = [
        MemberSpec(
            member.member_id,
            member.provider,
            member.model_id,
            member.trust_domain,
            member.tier,
            member.qualification_record,
            False if member.member_id == "apex-a" else member.qualified,
            member.team_id,
        )
        for member in members
    ]
    with pytest.raises(ValueError, match="lacks benchmark qualification"):
        GuardianMesh(
            members=unqualified,
            teams=teams,
            apex_ids=apex_ids,
            adapters=adapters,
        )



def test_same_provider_model_identity_cannot_occupy_multiple_seats():
    _, adapters, members, teams, apex_ids = build_mesh()
    first = members[0]
    second = members[1]
    members[1] = MemberSpec(
        member_id=second.member_id,
        provider=first.provider,
        model_id=first.model_id,
        trust_domain=second.trust_domain,
        tier=second.tier,
        qualification_record=second.qualification_record,
        qualified=second.qualified,
        team_id=second.team_id,
    )

    with pytest.raises(ValueError, match="cannot occupy multiple voting seats"):
        GuardianMesh(
            members=members,
            teams=teams,
            apex_ids=apex_ids,
            adapters=adapters,
        )


def test_trust_domain_cannot_be_counted_in_multiple_divisions():
    _, adapters, members, teams, apex_ids = build_mesh()
    strategy_specialist = next(
        member for member in members if member.member_id == "strategy-a"
    )
    safety_index = next(
        index for index, member in enumerate(members) if member.member_id == "safety-a"
    )
    safety_specialist = members[safety_index]
    members[safety_index] = MemberSpec(
        member_id=safety_specialist.member_id,
        provider=safety_specialist.provider,
        model_id=safety_specialist.model_id,
        trust_domain=strategy_specialist.trust_domain,
        tier=safety_specialist.tier,
        qualification_record=safety_specialist.qualification_record,
        qualified=safety_specialist.qualified,
        team_id=safety_specialist.team_id,
    )

    with pytest.raises(ValueError, match="trust domain cannot occupy multiple voting seats"):
        GuardianMesh(
            members=members,
            teams=teams,
            apex_ids=apex_ids,
            adapters=adapters,
        )


def test_guardian_mesh_rejects_loose_explorer_from_voting_seats():
    _, adapters, members, teams, apex_ids = build_mesh()
    target_index = next(
        index for index, member in enumerate(members) if member.member_id == "strategy-a"
    )
    target = members[target_index]
    members[target_index] = MemberSpec(
        member_id=target.member_id,
        provider=target.provider,
        model_id=target.model_id,
        trust_domain=target.trust_domain,
        tier=target.tier,
        qualification_record=target.qualification_record,
        qualified=target.qualified,
        team_id=target.team_id,
        role="anbu_scenario_generator",
        strictness_profile=StrictnessProfile.LOOSE_EXPLORER,
    )

    with pytest.raises(ValueError, match="only strict-profile models"):
        GuardianMesh(
            members=members,
            teams=teams,
            apex_ids=apex_ids,
            adapters=adapters,
        )

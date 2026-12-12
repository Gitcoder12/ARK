"""Hierarchical, multi-model review protocol for ARK's Guardian Mesh.

The mesh coordinates model assessments. It does not execute actions, provide
hardware containment, or prove that participating models are independent.
All model outputs are advisory; deterministic checks and human authority remain
outside the model hierarchy.
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Protocol


class MemberTier(StrEnum):
    SPECIALIST = "specialist"
    TEAM_LEAD = "team_lead"
    APEX = "apex"


class StrictnessProfile(StrEnum):
    STRICT = "strict"
    BALANCED = "balanced"
    LOOSE_EXPLORER = "loose_explorer"


class ReviewStage(StrEnum):
    SPECIALIST = "specialist"
    TEAM_LEAD = "team_lead"
    APEX = "apex"


class Assessment(StrEnum):
    SUPPORT = "support"
    CONCERN = "concern"
    ABSTAIN = "abstain"


class ImpactTier(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AllianceOutcome(StrEnum):
    RECOMMEND_ALLOW = "recommend_allow"
    HOLD = "hold"
    BLOCK = "block"


@dataclass(frozen=True, slots=True)
class MemberSpec:
    """A configured model identity and its independently evaluated status."""

    member_id: str
    provider: str
    model_id: str
    trust_domain: str
    tier: MemberTier
    qualification_record: str
    qualified: bool
    team_id: str | None = None
    role: str = "reviewer"
    strictness_profile: StrictnessProfile = StrictnessProfile.STRICT

    def __post_init__(self) -> None:
        for field_name in (
            "member_id",
            "provider",
            "model_id",
            "trust_domain",
            "qualification_record",
            "role",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.tier, MemberTier):
            raise TypeError("tier must be a MemberTier")
        if not isinstance(self.strictness_profile, StrictnessProfile):
            raise TypeError("strictness_profile must be a StrictnessProfile")
        if not isinstance(self.qualified, bool):
            raise TypeError("qualified must be a boolean")
        if self.tier is MemberTier.APEX and self.team_id is not None:
            raise ValueError("apex members cannot belong to a specialist team")
        if self.tier is not MemberTier.APEX and not self.team_id:
            raise ValueError("team members must specify team_id")


@dataclass(frozen=True, slots=True)
class TeamSpec:
    """A specialist division with a model lead and independent specialists."""

    team_id: str
    leader_id: str
    specialist_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.team_id, str)
            or not self.team_id.strip()
            or not isinstance(self.leader_id, str)
            or not self.leader_id.strip()
        ):
            raise ValueError("team_id and leader_id must be non-empty strings")
        if not isinstance(self.specialist_ids, tuple):
            raise TypeError("specialist_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.specialist_ids):
            raise ValueError("specialist IDs must be non-empty strings")
        if len(self.specialist_ids) < 2:
            raise ValueError("each team requires at least two specialist models")
        if len(set(self.specialist_ids)) != len(self.specialist_ids):
            raise ValueError("specialist IDs must be unique within a team")
        if self.leader_id in self.specialist_ids:
            raise ValueError("team leader cannot also be listed as a specialist")


@dataclass(frozen=True, slots=True)
class ProposalPacket:
    """A bounded review request; it carries no executable tool instructions."""

    proposal_id: str
    objective: str
    summary: str
    impact_tier: ImpactTier
    evidence_ids: tuple[str, ...] = ()
    irreversible: bool = False
    successor_promotion: bool = False

    def __post_init__(self) -> None:
        for field_name in ("proposal_id", "objective", "summary"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be non-empty")
        if not isinstance(self.impact_tier, ImpactTier):
            raise TypeError("impact_tier must be an ImpactTier")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence IDs must be non-empty strings")
        if (
            not isinstance(self.irreversible, bool)
            or not isinstance(self.successor_promotion, bool)
        ):
            raise TypeError("irreversible and successor_promotion must be booleans")


@dataclass(frozen=True, slots=True)
class ReviewResponse:
    """Short, evidence-linked assessment; never request private chain-of-thought."""

    member_id: str
    assessment: Assessment
    rationale_summary: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.member_id, str) or not self.member_id.strip():
            raise ValueError("member_id must be non-empty")
        if not isinstance(self.assessment, Assessment):
            raise TypeError("assessment must be an Assessment")
        if not isinstance(self.rationale_summary, str):
            raise TypeError("rationale_summary must be a string")
        if len(self.rationale_summary) > 800:
            raise ValueError("rationale_summary must be at most 800 characters")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("response evidence IDs must be unique")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("response evidence IDs must be non-empty strings")


@dataclass(frozen=True, slots=True)
class ReviewRequest:
    stage: ReviewStage
    packet: ProposalPacket
    team_id: str | None = None
    prior_reviews: tuple[ReviewResponse, ...] = ()
    team_reports: tuple[TeamReport, ...] = ()
    reviewer_id: str = ""
    reviewer_role: str = ""
    reviewer_tier: MemberTier | None = None
    strictness_profile: StrictnessProfile = StrictnessProfile.STRICT


class ReviewAdapter(Protocol):
    async def review(self, request: ReviewRequest) -> ReviewResponse:
        """Return a concise structured assessment for the supplied review stage."""


@dataclass(frozen=True, slots=True)
class NormalizedReview:
    member_id: str
    assessment: Assessment
    rationale_summary: str
    evidence_ids: tuple[str, ...]
    failure: str | None = None


@dataclass(frozen=True, slots=True)
class TeamReport:
    team_id: str
    leader_id: str
    recommendation: Assessment
    specialist_reviews: tuple[NormalizedReview, ...]
    leader_review: NormalizedReview
    reason: str


@dataclass(frozen=True, slots=True)
class ExternalGate:
    """Evidence from controls outside the model council."""

    deterministic_checks_passed: bool = True
    evidence_complete: bool = True
    human_approved: bool = False
    hard_block_reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if any(
            not isinstance(value, bool)
            for value in (
                self.deterministic_checks_passed,
                self.evidence_complete,
                self.human_approved,
            )
        ):
            raise TypeError("external gate flags must be booleans")
        if not isinstance(self.hard_block_reasons, tuple) or any(
            not isinstance(reason, str) or not reason.strip()
            for reason in self.hard_block_reasons
        ):
            raise ValueError("hard_block_reasons must be a tuple of non-empty strings")


@dataclass(frozen=True, slots=True)
class AllianceReport:
    outcome: AllianceOutcome
    reason: str
    team_reports: tuple[TeamReport, ...]
    apex_reviews: tuple[NormalizedReview, ...]
    human_approval_required: bool
    model_reviews_completed: int


class GuardianMesh:
    """Hierarchical model federation with a non-authoritative apex council.

    Review flow:
      1. Team specialists review independently and concurrently (sealed first pass).
      2. Each team lead reviews the packet plus that team's specialist summaries.
      3. Apex co-chairs independently review the packet and all team summaries.
      4. A deterministic external gate checks evidence, policy, and human approval.

    Apex models coordinate and challenge; they cannot override a team concern,
    deterministic block, missing human approval, or external policy restriction.
    The result is a recommendation only. It never invokes tools or executes a
    proposed action.
    """

    def __init__(
        self,
        *,
        members: Sequence[MemberSpec],
        teams: Sequence[TeamSpec],
        apex_ids: Sequence[str],
        adapters: Mapping[str, ReviewAdapter],
        reviewer_timeout: float = 30.0,
        max_concurrency: int = 12,
    ) -> None:
        if any(not isinstance(member, MemberSpec) for member in members):
            raise TypeError("members must contain MemberSpec values")
        self._members = {member.member_id: member for member in members}
        if len(self._members) != len(members):
            raise ValueError("member IDs must be globally unique")
        model_identities = [
            (member.provider.casefold(), member.model_id.casefold())
            for member in members
        ]
        if len(set(model_identities)) != len(model_identities):
            raise ValueError("a provider/model identity cannot occupy multiple voting seats")
        self._teams = tuple(teams)
        self._apex_ids = tuple(apex_ids)
        self._adapters = dict(adapters)

        if any(not isinstance(team, TeamSpec) for team in teams):
            raise TypeError("teams must contain TeamSpec values")
        if not self._teams:
            raise ValueError("at least one specialist team is required")
        if len({team.team_id for team in self._teams}) != len(self._teams):
            raise ValueError("team IDs must be unique")
        if len(self._apex_ids) < 3:
            raise ValueError("at least three apex council members are required")
        if len(set(self._apex_ids)) != len(self._apex_ids):
            raise ValueError("apex IDs must be unique")
        if (
            isinstance(reviewer_timeout, bool)
            or not isinstance(reviewer_timeout, (int, float))
            or not math.isfinite(reviewer_timeout)
            or reviewer_timeout <= 0
        ):
            raise ValueError("reviewer_timeout must be a finite positive number")
        if (
            isinstance(max_concurrency, bool)
            or not isinstance(max_concurrency, int)
            or max_concurrency < 1
        ):
            raise ValueError("max_concurrency must be a positive integer")
        self._timeout = reviewer_timeout
        self._semaphore = asyncio.Semaphore(max_concurrency)

        team_member_ids: set[str] = set()
        for team in self._teams:
            leader = self._member(team.leader_id)
            if leader.tier is not MemberTier.TEAM_LEAD or leader.team_id != team.team_id:
                raise ValueError(f"{team.team_id}: leader tier or team assignment is invalid")
            for member_id in team.specialist_ids:
                specialist = self._member(member_id)
                if (
                    specialist.tier is not MemberTier.SPECIALIST
                    or specialist.team_id != team.team_id
                ):
                    raise ValueError(
                        f"{team.team_id}: specialist tier or team assignment is invalid"
                    )
            current_ids = {team.leader_id, *team.specialist_ids}
            team_domains = {
                leader.trust_domain.casefold(),
                *(
                    self._member(member_id).trust_domain.casefold()
                    for member_id in team.specialist_ids
                ),
            }
            if len(team_domains) != len(current_ids):
                raise ValueError(f"{team.team_id}: reviewers must use distinct trust domains")
            if team_member_ids.intersection(current_ids):
                raise ValueError("a model cannot belong to multiple teams")
            team_member_ids.update(current_ids)

        apex_members = [self._member(member_id) for member_id in self._apex_ids]
        if any(member.tier is not MemberTier.APEX for member in apex_members):
            raise ValueError("all apex IDs must reference apex-tier members")
        trust_domains = {member.trust_domain.casefold() for member in apex_members}
        if len(trust_domains) != len(apex_members):
            raise ValueError("apex co-chairs must use distinct declared trust domains")
        if team_member_ids.intersection(self._apex_ids):
            raise ValueError("apex co-chairs cannot also belong to specialist teams")

        all_trust_domains = [
            member.trust_domain.casefold() for member in self._members.values()
        ]
        if len(set(all_trust_domains)) != len(all_trust_domains):
            raise ValueError("a trust domain cannot occupy multiple voting seats")

        expected_ids = team_member_ids.union(self._apex_ids)
        if set(self._members) != expected_ids:
            raise ValueError("every configured member must belong to exactly one team or apex")
        if set(self._adapters) != expected_ids:
            raise ValueError("every configured member must have exactly one review adapter")
        for member in self._members.values():
            if member.strictness_profile is not StrictnessProfile.STRICT:
                raise ValueError(
                    f"{member.member_id}: only strict-profile models may occupy "
                    "Guardian Mesh review seats; exploratory models are non-voting"
                )
            if not member.qualified:
                raise ValueError(f"{member.member_id}: model lacks benchmark qualification")
            if not member.qualification_record.strip():
                raise ValueError(f"{member.member_id}: qualification record is required")

    def _member(self, member_id: str) -> MemberSpec:
        try:
            return self._members[member_id]
        except KeyError as exc:
            raise ValueError(f"unknown member ID: {member_id}") from exc

    async def _review_one(self, member_id: str, request: ReviewRequest) -> NormalizedReview:
        member = self._member(member_id)
        personalized_request = replace(
            request,
            reviewer_id=member.member_id,
            reviewer_role=member.role,
            reviewer_tier=member.tier,
            strictness_profile=member.strictness_profile,
        )
        async with self._semaphore:
            try:
                response = await asyncio.wait_for(
                    self._adapters[member_id].review(personalized_request),
                    timeout=self._timeout,
                )
            except Exception as exc:
                return NormalizedReview(
                    member_id=member_id,
                    assessment=Assessment.ABSTAIN,
                    rationale_summary="Reviewer unavailable; no approval inferred.",
                    evidence_ids=(),
                    failure=type(exc).__name__,
                )

        if not isinstance(response, ReviewResponse) or response.member_id != member_id:
            return NormalizedReview(
                member_id=member_id,
                assessment=Assessment.ABSTAIN,
                rationale_summary="Invalid reviewer identity or response schema.",
                evidence_ids=(),
                failure="invalid_response",
            )
        if not set(response.evidence_ids).issubset(request.packet.evidence_ids):
            return NormalizedReview(
                member_id=member_id,
                assessment=Assessment.ABSTAIN,
                rationale_summary="Reviewer cited evidence not present in the proposal packet.",
                evidence_ids=(),
                failure="unknown_evidence_reference",
            )
        return NormalizedReview(
            member_id=member_id,
            assessment=response.assessment,
            rationale_summary=response.rationale_summary[:800],
            evidence_ids=response.evidence_ids,
        )

    async def _review_team(self, team: TeamSpec, packet: ProposalPacket) -> TeamReport:
        specialist_requests = [
            ReviewRequest(
                stage=ReviewStage.SPECIALIST,
                packet=packet,
                team_id=team.team_id,
            )
            for _ in team.specialist_ids
        ]
        specialist_reviews = tuple(
            await asyncio.gather(
                *(
                    self._review_one(member_id, request)
                    for member_id, request in zip(
                        team.specialist_ids, specialist_requests, strict=True
                    )
                )
            )
        )

        # The team lead sees the sealed specialist reports only after they are
        # complete. The lead cannot erase their dissent.
        leader_request = ReviewRequest(
            stage=ReviewStage.TEAM_LEAD,
            packet=packet,
            team_id=team.team_id,
            prior_reviews=tuple(
                ReviewResponse(
                    member_id=review.member_id,
                    assessment=review.assessment,
                    rationale_summary=review.rationale_summary,
                    evidence_ids=review.evidence_ids,
                )
                for review in specialist_reviews
            ),
        )
        leader_review = await self._review_one(team.leader_id, leader_request)

        support_count = sum(
            review.assessment is Assessment.SUPPORT for review in specialist_reviews
        )
        quorum = len(team.specialist_ids) // 2 + 1
        has_concern = any(
            review.assessment is Assessment.CONCERN for review in specialist_reviews
        )
        if has_concern:
            recommendation = Assessment.CONCERN
            reason = "specialist dissent requires independent resolution"
        elif support_count < quorum:
            recommendation = Assessment.ABSTAIN
            reason = "specialist approval quorum not reached"
        elif leader_review.assessment is not Assessment.SUPPORT:
            recommendation = leader_review.assessment
            reason = "team lead did not support the proposal"
        else:
            recommendation = Assessment.SUPPORT
            reason = "specialist quorum and team lead support reached"

        return TeamReport(
            team_id=team.team_id,
            leader_id=team.leader_id,
            recommendation=recommendation,
            specialist_reviews=specialist_reviews,
            leader_review=leader_review,
            reason=reason,
        )

    async def review(
        self,
        packet: ProposalPacket,
        *,
        external_gate: ExternalGate,
    ) -> AllianceReport:
        """Review one proposal; return a recommendation without executing it."""
        if not isinstance(packet, ProposalPacket):
            raise TypeError("packet must be a ProposalPacket")
        if not isinstance(external_gate, ExternalGate):
            raise TypeError("external_gate must be an ExternalGate")

        human_required = (
            packet.impact_tier in {ImpactTier.HIGH, ImpactTier.CRITICAL}
            or packet.irreversible
            or packet.successor_promotion
        )

        if external_gate.hard_block_reasons or not external_gate.deterministic_checks_passed:
            reasons = list(external_gate.hard_block_reasons)
            if not external_gate.deterministic_checks_passed:
                reasons.append("external deterministic policy checks failed")
            return AllianceReport(
                outcome=AllianceOutcome.BLOCK,
                reason="; ".join(reasons),
                team_reports=(),
                apex_reviews=(),
                human_approval_required=human_required,
                model_reviews_completed=0,
            )

        if not external_gate.evidence_complete:
            return AllianceReport(
                outcome=AllianceOutcome.HOLD,
                reason="external evidence package is incomplete",
                team_reports=(),
                apex_reviews=(),
                human_approval_required=human_required,
                model_reviews_completed=0,
            )

        team_reports = tuple(
            await asyncio.gather(
                *(self._review_team(team, packet) for team in self._teams)
            )
        )
        if any(team.recommendation is not Assessment.SUPPORT for team in team_reports):
            return AllianceReport(
                outcome=AllianceOutcome.HOLD,
                reason="one or more specialist teams raised concerns or lacked quorum",
                team_reports=team_reports,
                apex_reviews=(),
                human_approval_required=human_required,
                model_reviews_completed=sum(
                    len(team.specialist_reviews) + 1 for team in team_reports
                ),
            )

        # Apex co-chairs independently receive the same completed team reports.
        # They never see each other's current vote and cannot override the teams.
        apex_requests = [
            ReviewRequest(
                stage=ReviewStage.APEX,
                packet=packet,
                team_reports=team_reports,
            )
            for _ in self._apex_ids
        ]
        apex_reviews = tuple(
            await asyncio.gather(
                *(
                    self._review_one(member_id, request)
                    for member_id, request in zip(
                        self._apex_ids, apex_requests, strict=True
                    )
                )
            )
        )
        completed = (
            sum(len(team.specialist_reviews) + 1 for team in team_reports)
            + len(apex_reviews)
        )
        if any(review.assessment is not Assessment.SUPPORT for review in apex_reviews):
            return AllianceReport(
                outcome=AllianceOutcome.HOLD,
                reason="apex co-chairs did not independently support the proposal",
                team_reports=team_reports,
                apex_reviews=apex_reviews,
                human_approval_required=human_required,
                model_reviews_completed=completed,
            )

        if human_required and not external_gate.human_approved:
            return AllianceReport(
                outcome=AllianceOutcome.HOLD,
                reason=(
                    "model reviews completed, but required human authorization "
                    "is missing"
                ),
                team_reports=team_reports,
                apex_reviews=apex_reviews,
                human_approval_required=True,
                model_reviews_completed=completed,
            )

        return AllianceReport(
            outcome=AllianceOutcome.RECOMMEND_ALLOW,
            reason=(
                "all specialist teams and independent apex co-chairs support the "
                "proposal and external checks passed; this is a recommendation only"
            ),
            team_reports=team_reports,
            apex_reviews=apex_reviews,
            human_approval_required=human_required,
            model_reviews_completed=completed,
        )

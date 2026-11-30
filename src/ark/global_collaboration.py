"""Federated collaboration registry for ARK GLOBAL.

This is a local, in-memory research MVP. It coordinates metadata and explicit
commitments; it does not authenticate identities, move money, transfer data,
or enforce remote organization policy. Production deployments need durable
storage, federated identity, transactional authorization, and security review.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from enum import StrEnum
from uuid import uuid4


class GlobalError(ValueError):
    """Raised when a collaboration operation violates registry rules."""


class OrganizationKind(StrEnum):
    UNIVERSITY = "university"
    RESEARCH_LAB = "research_lab"
    COMPANY = "company"
    PUBLIC_BODY = "public_body"
    NONPROFIT = "nonprofit"
    FUNDER = "funder"
    OTHER = "other"


class RecordStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    WITHDRAWN = "withdrawn"


class ProjectStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MembershipStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    REVOKED = "revoked"


class Role(StrEnum):
    OBSERVER = "observer"
    CONTRIBUTOR = "contributor"
    OPERATOR = "operator"
    REVIEWER = "reviewer"
    BUDGET_APPROVER = "budget_approver"
    ADMIN = "admin"


class DataTier(StrEnum):
    PUBLIC = "public"
    CONSORTIUM = "consortium"
    RESTRICTED = "restricted"
    EMBARGOED = "embargoed"


class CommitmentKind(StrEnum):
    CASH_GRANT = "cash_grant"
    COMPUTE = "compute"
    PEOPLE = "people"
    DATASET = "dataset"
    EQUIPMENT = "equipment"
    SERVICE = "service"


@dataclass(frozen=True)
class Organization:
    organization_id: str
    name: str
    kind: OrganizationKind
    jurisdictions: tuple[str, ...] = ()
    verified_domains: tuple[str, ...] = ()
    status: RecordStatus = RecordStatus.ACTIVE


@dataclass(frozen=True)
class Team:
    team_id: str
    name: str
    organization_ids: tuple[str, ...]
    lead_person_id: str
    steward_id: str
    charter: str = ""
    status: RecordStatus = RecordStatus.ACTIVE


@dataclass(frozen=True)
class Membership:
    membership_id: str
    person_id: str
    team_id: str
    project_id: str
    role: Role
    status: MembershipStatus
    invited_by: str
    accepted_at: float | None = None
    expires_at: float | None = None


@dataclass(frozen=True)
class Project:
    project_id: str
    name: str
    research_question: str
    owner_organization_id: str
    organization_ids: tuple[str, ...]
    team_ids: tuple[str, ...]
    steward_id: str
    data_tier: DataTier
    status: ProjectStatus = ProjectStatus.PROPOSED
    budget_currency: str = "USD"


@dataclass(frozen=True)
class WorkPackage:
    work_package_id: str
    project_id: str
    title: str
    owner_team_id: str
    deliverables: tuple[str, ...]
    dependencies: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModelRegistration:
    registration_id: str
    project_id: str
    provider: str
    model_id: str
    revision: str
    organization_id: str
    region: str | None = None
    terms_reference: str | None = None


@dataclass(frozen=True)
class ExperimentManifest:
    manifest_id: str
    project_id: str
    work_package_id: str
    repository_commit: str
    model_registration_id: str
    protocol_version: str
    seeds: tuple[int, ...]
    configuration_sha256: str
    dataset_reference: str | None = None
    data_tier: DataTier = DataTier.CONSORTIUM


@dataclass(frozen=True)
class ResourceCommitment:
    commitment_id: str
    project_id: str
    organization_id: str
    kind: CommitmentKind
    description: str
    quantity: float
    unit: str
    currency: str | None
    amount: float | None
    period: str
    restrictions: str
    approved_by: tuple[str, ...]
    status: str = "committed"


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    event_type: str
    actor_id: str
    subject_id: str
    occurred_at: float
    details: tuple[tuple[str, str], ...]
    previous_hash: str
    event_hash: str


class GlobalRegistry:
    """Local registry with explicit acceptance and append-only audit events.

    Actor IDs are assertions supplied by the caller, not authenticated
    identities. This registry is suitable for prototypes and tests only.
    """

    def __init__(self) -> None:
        self._organizations: dict[str, Organization] = {}
        self._teams: dict[str, Team] = {}
        self._projects: dict[str, Project] = {}
        self._memberships: dict[str, Membership] = {}
        self._work_packages: dict[str, WorkPackage] = {}
        self._models: dict[str, ModelRegistration] = {}
        self._manifests: dict[str, ExperimentManifest] = {}
        self._commitments: dict[str, ResourceCommitment] = {}
        self._events: list[AuditEvent] = []

    @staticmethod
    def _text(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise GlobalError(f"{field_name} must be a non-empty string")
        return value.strip()

    @staticmethod
    def _time(value: float) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise GlobalError("timestamp must be numeric")
        result = float(value)
        if not math.isfinite(result):
            raise GlobalError("timestamp must be finite")
        return result

    @staticmethod
    def _unique(values: Iterable[str], field_name: str) -> tuple[str, ...]:
        result = tuple(dict.fromkeys(GlobalRegistry._text(v, field_name) for v in values))
        if not result:
            raise GlobalError(f"{field_name} must contain at least one value")
        return result

    def _event(self, event_type: str, actor: str, subject: str, now: float, **details: object) -> None:
        actor = self._text(actor, "actor_id")
        subject = self._text(subject, "subject_id")
        timestamp = self._time(now)
        normalized = tuple(sorted((key, str(value)) for key, value in details.items()))
        previous = self._events[-1].event_hash if self._events else "0" * 64
        payload = {
            "sequence": len(self._events) + 1,
            "event_type": event_type,
            "actor_id": actor,
            "subject_id": subject,
            "occurred_at": timestamp,
            "details": dict(normalized),
            "previous_hash": previous,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        self._events.append(
            AuditEvent(
                sequence=payload["sequence"],
                event_type=event_type,
                actor_id=actor,
                subject_id=subject,
                occurred_at=timestamp,
                details=normalized,
                previous_hash=previous,
                event_hash=digest,
            )
        )

    @property
    def audit_events(self) -> tuple[AuditEvent, ...]:
        return tuple(self._events)

    @property
    def organizations(self) -> tuple[Organization, ...]:
        return tuple(self._organizations[k] for k in sorted(self._organizations))

    @property
    def teams(self) -> tuple[Team, ...]:
        return tuple(self._teams[k] for k in sorted(self._teams))

    @property
    def projects(self) -> tuple[Project, ...]:
        return tuple(self._projects[k] for k in sorted(self._projects))

    @property
    def commitments(self) -> tuple[ResourceCommitment, ...]:
        return tuple(self._commitments[k] for k in sorted(self._commitments))

    def register_organization(
        self, name: str, kind: OrganizationKind, *, actor_id: str, now: float,
        jurisdictions: Iterable[str] = (), verified_domains: Iterable[str] = (),
    ) -> Organization:
        name = self._text(name, "name")
        actor = self._text(actor_id, "actor_id")
        if not isinstance(kind, OrganizationKind):
            raise GlobalError("kind must be an OrganizationKind")
        org = Organization(
            organization_id=f"org-{uuid4().hex}",
            name=name,
            kind=kind,
            jurisdictions=tuple(sorted(set(jurisdictions))),
            verified_domains=tuple(sorted(set(verified_domains))),
        )
        self._organizations[org.organization_id] = org
        self._event("organization_registered", actor, org.organization_id, now, kind=kind.value)
        return org

    def register_team(
        self, name: str, organization_ids: Iterable[str], *, lead_person_id: str,
        steward_id: str, actor_id: str, now: float, charter: str = "",
    ) -> Team:
        name = self._text(name, "name")
        org_ids = self._unique(organization_ids, "organization_id")
        for org_id in org_ids:
            self._require_active_org(org_id)
        lead = self._text(lead_person_id, "lead_person_id")
        steward = self._text(steward_id, "steward_id")
        team = Team(
            team_id=f"team-{uuid4().hex}", name=name, organization_ids=org_ids,
            lead_person_id=lead, steward_id=steward, charter=charter.strip(),
        )
        self._teams[team.team_id] = team
        self._event("team_registered", actor_id, team.team_id, now, organizations=org_ids)
        return team

    def create_project(
        self, name: str, research_question: str, owner_organization_id: str,
        organization_ids: Iterable[str], team_ids: Iterable[str], *, steward_id: str,
        actor_id: str, now: float, data_tier: DataTier = DataTier.CONSORTIUM,
        budget_currency: str = "USD",
    ) -> Project:
        name = self._text(name, "name")
        question = self._text(research_question, "research_question")
        owner = self._require_active_org(owner_organization_id)
        org_ids = self._unique((owner, *organization_ids), "organization_id")
        for org_id in org_ids:
            self._require_active_org(org_id)
        team_values = tuple(dict.fromkeys(self._text(v, "team_id") for v in team_ids))
        if not team_values:
            raise GlobalError("team_ids must contain at least one team")
        for team_id in team_values:
            team = self._require_team(team_id)
            if not set(team.organization_ids).intersection(org_ids):
                raise GlobalError("each project team must belong to a participating organization")
        if not isinstance(data_tier, DataTier):
            raise GlobalError("data_tier must be a DataTier")
        currency = self._text(budget_currency, "budget_currency").upper()
        if len(currency) != 3 or not currency.isalpha():
            raise GlobalError("budget_currency must be a three-letter currency code")
        project = Project(
            project_id=f"project-{uuid4().hex}", name=name, research_question=question,
            owner_organization_id=owner, organization_ids=org_ids, team_ids=team_values,
            steward_id=self._text(steward_id, "steward_id"), data_tier=data_tier,
            budget_currency=currency,
        )
        self._projects[project.project_id] = project
        self._event("project_created", actor_id, project.project_id, now, organizations=org_ids, teams=team_values)
        return project

    def set_project_status(
        self, project_id: str, status: ProjectStatus, *, actor_id: str, now: float,
    ) -> Project:
        project = self._require_project(project_id)
        if not isinstance(status, ProjectStatus):
            raise GlobalError("status must be a ProjectStatus")
        allowed = {
            ProjectStatus.PROPOSED: {ProjectStatus.ACTIVE, ProjectStatus.CANCELLED},
            ProjectStatus.ACTIVE: {ProjectStatus.PAUSED, ProjectStatus.COMPLETED, ProjectStatus.CANCELLED},
            ProjectStatus.PAUSED: {ProjectStatus.ACTIVE, ProjectStatus.CANCELLED},
            ProjectStatus.COMPLETED: set(),
            ProjectStatus.CANCELLED: set(),
        }
        if status not in allowed[project.status]:
            raise GlobalError(f"invalid project transition: {project.status.value} -> {status.value}")
        updated = Project(**{**asdict(project), "status": status})
        self._projects[project.project_id] = updated
        self._event("project_status_changed", actor_id, project.project_id, now, status=status.value)
        return updated

    def invite_member(
        self, person_id: str, team_id: str, project_id: str, role: Role, *,
        invited_by: str, actor_id: str, now: float, expires_at: float | None = None,
    ) -> Membership:
        person = self._text(person_id, "person_id")
        team = self._require_team(team_id)
        project = self._require_project(project_id)
        if team_id not in project.team_ids:
            raise GlobalError("team is not a participant in this project")
        if not isinstance(role, Role):
            raise GlobalError("role must be a Role")
        timestamp = self._time(now)
        expiry = self._time(expires_at) if expires_at is not None else None
        if expiry is not None and expiry <= timestamp:
            raise GlobalError("expires_at must be later than invitation time")
        membership = Membership(
            membership_id=f"membership-{uuid4().hex}", person_id=person, team_id=team.team_id,
            project_id=project.project_id, role=role, status=MembershipStatus.PENDING,
            invited_by=self._text(invited_by, "invited_by"), expires_at=expiry,
        )
        self._memberships[membership.membership_id] = membership
        self._event("membership_invited", actor_id, membership.membership_id, timestamp, role=role.value)
        return membership

    def accept_membership(self, membership_id: str, *, person_id: str, now: float) -> Membership:
        membership = self._require_membership(membership_id)
        actor = self._text(person_id, "person_id")
        timestamp = self._time(now)
        if actor != membership.person_id:
            raise GlobalError("only the invited person can accept membership")
        if membership.status is not MembershipStatus.PENDING:
            raise GlobalError("membership is not pending")
        if membership.expires_at is not None and timestamp >= membership.expires_at:
            raise GlobalError("membership invitation has expired")
        updated = Membership(**{**asdict(membership), "status": MembershipStatus.ACTIVE, "accepted_at": timestamp})
        self._memberships[membership_id] = updated
        self._event("membership_accepted", actor, membership_id, timestamp, team_id=membership.team_id)
        return updated

    def revoke_membership(self, membership_id: str, *, actor_id: str, now: float) -> Membership:
        membership = self._require_membership(membership_id)
        if membership.status is MembershipStatus.REVOKED:
            return membership
        updated = Membership(**{**asdict(membership), "status": MembershipStatus.REVOKED})
        self._memberships[membership_id] = updated
        self._event("membership_revoked", actor_id, membership_id, now)
        return updated

    def create_work_package(
        self, project_id: str, title: str, owner_team_id: str, deliverables: Iterable[str], *,
        actor_id: str, now: float, dependencies: Iterable[str] = (),
    ) -> WorkPackage:
        project = self._require_project(project_id)
        if project.status not in {ProjectStatus.PROPOSED, ProjectStatus.ACTIVE}:
            raise GlobalError("cannot add work packages to a closed or paused project")
        if owner_team_id not in project.team_ids:
            raise GlobalError("work package owner must be a project team")
        deliverable_values = self._unique(deliverables, "deliverable")
        dependency_values = tuple(dict.fromkeys(dependencies))
        for dependency in dependency_values:
            if dependency not in self._work_packages:
                raise GlobalError(f"unknown work package dependency: {dependency}")
            if self._work_packages[dependency].project_id != project_id:
                raise GlobalError("work package dependency must belong to the same project")
        package = WorkPackage(
            work_package_id=f"wp-{uuid4().hex}", project_id=project_id,
            title=self._text(title, "title"), owner_team_id=owner_team_id,
            deliverables=deliverable_values, dependencies=dependency_values,
        )
        self._work_packages[package.work_package_id] = package
        self._event("work_package_created", actor_id, package.work_package_id, now, owner_team_id=owner_team_id)
        return package

    def register_model(
        self, project_id: str, provider: str, model_id: str, revision: str,
        organization_id: str, *, actor_id: str, now: float,
        region: str | None = None, terms_reference: str | None = None,
    ) -> ModelRegistration:
        project = self._require_project(project_id)
        org_id = self._require_active_org(organization_id)
        if org_id not in project.organization_ids:
            raise GlobalError("model provider organization must participate in the project")
        record = ModelRegistration(
            registration_id=f"model-{uuid4().hex}", project_id=project_id,
            provider=self._text(provider, "provider"), model_id=self._text(model_id, "model_id"),
            revision=self._text(revision, "revision"), organization_id=org_id,
            region=region.strip() if region else None,
            terms_reference=terms_reference.strip() if terms_reference else None,
        )
        self._models[record.registration_id] = record
        self._event("model_registered", actor_id, record.registration_id, now, model=record.model_id, revision=record.revision)
        return record

    def record_experiment(
        self, project_id: str, work_package_id: str, repository_commit: str,
        model_registration_id: str, protocol_version: str, seeds: Iterable[int],
        configuration_sha256: str, *, actor_id: str, now: float,
        dataset_reference: str | None = None, data_tier: DataTier = DataTier.CONSORTIUM,
    ) -> ExperimentManifest:
        project = self._require_project(project_id)
        package = self._work_packages.get(work_package_id)
        if package is None or package.project_id != project_id:
            raise GlobalError("work package does not belong to this project")
        model = self._models.get(model_registration_id)
        if model is None or model.project_id != project_id:
            raise GlobalError("model registration does not belong to this project")
        seed_values = tuple(seeds)
        if not seed_values or any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seed_values):
            raise GlobalError("seeds must contain at least one integer")
        digest = self._text(configuration_sha256, "configuration_sha256").lower()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise GlobalError("configuration_sha256 must be a 64-character SHA-256 hex digest")
        if not isinstance(data_tier, DataTier):
            raise GlobalError("data_tier must be a DataTier")
        tier_rank = {
            DataTier.PUBLIC: 0,
            DataTier.CONSORTIUM: 1,
            DataTier.RESTRICTED: 2,
            DataTier.EMBARGOED: 3,
        }
        if tier_rank[data_tier] < tier_rank[project.data_tier]:
            raise GlobalError("experiment data tier cannot be less restrictive than the project")
        manifest = ExperimentManifest(
            manifest_id=f"experiment-{uuid4().hex}", project_id=project_id,
            work_package_id=work_package_id,
            repository_commit=self._text(repository_commit, "repository_commit"),
            model_registration_id=model_registration_id,
            protocol_version=self._text(protocol_version, "protocol_version"),
            seeds=seed_values, configuration_sha256=digest,
            dataset_reference=dataset_reference.strip() if dataset_reference else None,
            data_tier=data_tier,
        )
        self._manifests[manifest.manifest_id] = manifest
        self._event("experiment_manifest_recorded", actor_id, manifest.manifest_id, now, model_revision=model.revision)
        return manifest

    def record_commitment(
        self, project_id: str, organization_id: str, kind: CommitmentKind,
        description: str, quantity: float, unit: str, period: str, *,
        actor_id: str, approvers: Iterable[str], now: float,
        currency: str | None = None, amount: float | None = None,
        restrictions: str = "",
    ) -> ResourceCommitment:
        project = self._require_project(project_id)
        org_id = self._require_active_org(organization_id)
        if org_id not in project.organization_ids:
            raise GlobalError("commitment organization must participate in the project")
        if not isinstance(kind, CommitmentKind):
            raise GlobalError("kind must be a CommitmentKind")
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or not math.isfinite(quantity) or quantity <= 0:
            raise GlobalError("quantity must be a positive finite number")
        if amount is not None and (
            isinstance(amount, bool) or not isinstance(amount, (int, float))
            or not math.isfinite(amount) or amount < 0
        ):
            raise GlobalError("amount must be a non-negative finite number")
        if (currency is None) != (amount is None):
            raise GlobalError("currency and amount must be supplied together")
        normalized_currency = currency.upper() if currency else None
        if normalized_currency and (len(normalized_currency) != 3 or not normalized_currency.isalpha()):
            raise GlobalError("currency must be a three-letter code")
        approver_values = self._unique(approvers, "approver")
        if len(approver_values) < 2 or actor_id in approver_values:
            raise GlobalError("two distinct approvers, separate from the submitter, are required")
        commitment = ResourceCommitment(
            commitment_id=f"commitment-{uuid4().hex}", project_id=project_id,
            organization_id=org_id, kind=kind, description=self._text(description, "description"),
            quantity=float(quantity), unit=self._text(unit, "unit"),
            currency=normalized_currency, amount=float(amount) if amount is not None else None,
            period=self._text(period, "period"), restrictions=restrictions.strip(),
            approved_by=approver_values,
        )
        self._commitments[commitment.commitment_id] = commitment
        self._event("resource_commitment_recorded", actor_id, commitment.commitment_id, now, kind=kind.value, approvers=approver_values)
        return commitment

    def verify_audit_chain(self) -> bool:
        previous = "0" * 64
        for event in self._events:
            payload = {
                "sequence": event.sequence, "event_type": event.event_type,
                "actor_id": event.actor_id, "subject_id": event.subject_id,
                "occurred_at": event.occurred_at, "details": dict(event.details),
                "previous_hash": previous,
            }
            encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
            expected = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            if event.previous_hash != previous or event.event_hash != expected:
                return False
            previous = event.event_hash
        return True

    def _require_active_org(self, organization_id: str) -> str:
        key = self._text(organization_id, "organization_id")
        record = self._organizations.get(key)
        if record is None or record.status is not RecordStatus.ACTIVE:
            raise GlobalError(f"unknown or inactive organization: {key}")
        return key

    def _require_team(self, team_id: str) -> Team:
        key = self._text(team_id, "team_id")
        try:
            return self._teams[key]
        except KeyError as exc:
            raise GlobalError(f"unknown team: {key}") from exc

    def _require_project(self, project_id: str) -> Project:
        key = self._text(project_id, "project_id")
        try:
            return self._projects[key]
        except KeyError as exc:
            raise GlobalError(f"unknown project: {key}") from exc

    def _require_membership(self, membership_id: str) -> Membership:
        key = self._text(membership_id, "membership_id")
        try:
            return self._memberships[key]
        except KeyError as exc:
            raise GlobalError(f"unknown membership: {key}") from exc

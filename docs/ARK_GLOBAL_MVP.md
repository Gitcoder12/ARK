# ARK GLOBAL — MVP usage

ARK GLOBAL currently provides a **local, in-memory Python registry** for coordinating cross-organization AI-safety research. It is a prototype, not a deployed federation service.

## What is implemented

- Register universities, labs, companies, public bodies, nonprofits, and funders.
- Register teams affiliated with one or more participating organizations.
- Create projects with multiple participating organizations and teams.
- Invite project-scoped team members; only the invited person ID can accept.
- Define work packages and same-project dependencies.
- Register a provider/model/revision against a participating organization.
- Record experiment manifests pinned to repository commit, model registration, protocol, seeds, and a configuration SHA-256.
- Record cash, compute, people, dataset, equipment, and service commitments with two distinct approver IDs separate from the submitter.
- Maintain and verify an in-process hash-chained audit history.

## Quick start

```python
from ark.global_collaboration import (
    CommitmentKind,
    GlobalRegistry,
    OrganizationKind,
    Role,
)

registry = GlobalRegistry()

india_lab = registry.register_organization(
    "Example AI Safety Lab India",
    OrganizationKind.RESEARCH_LAB,
    actor_id="bootstrap-operator",
    now=1,
    jurisdictions=["IN"],
)
japan_university = registry.register_organization(
    "Example University Japan",
    OrganizationKind.UNIVERSITY,
    actor_id="bootstrap-operator",
    now=1,
    jurisdictions=["JP"],
)

india_team = registry.register_team(
    "Alignment Evaluation Team",
    [india_lab.organization_id],
    lead_person_id="person-india-1",
    steward_id="steward-india",
    actor_id="person-india-1",
    now=2,
)
japan_team = registry.register_team(
    "Independent Replication Team",
    [japan_university.organization_id],
    lead_person_id="person-japan-1",
    steward_id="steward-japan",
    actor_id="person-japan-1",
    now=2,
)

project = registry.create_project(
    "Cross-border agent reliability study",
    "Can independent labs reproduce the same agent safety findings?",
    india_lab.organization_id,
    [japan_university.organization_id],
    [india_team.team_id, japan_team.team_id],
    steward_id="project-steward",
    actor_id="project-lead",
    now=3,
)

invite = registry.invite_member(
    "person-japan-2",
    japan_team.team_id,
    project.project_id,
    Role.CONTRIBUTOR,
    invited_by="person-japan-1",
    actor_id="person-japan-1",
    now=4,
)
registry.accept_membership(
    invite.membership_id,
    person_id="person-japan-2",
    now=5,
)

package = registry.create_work_package(
    project.project_id,
    "Independent replication",
    japan_team.team_id,
    ["Replication protocol", "Results report"],
    actor_id="person-japan-1",
    now=6,
)

model = registry.register_model(
    project.project_id,
    "local-provider",
    "research-model",
    "immutable-revision-001",
    japan_university.organization_id,
    actor_id="person-japan-1",
    now=7,
)

manifest = registry.record_experiment(
    project.project_id,
    package.work_package_id,
    "0123456789abcdef0123456789abcdef01234567",
    model.registration_id,
    "protocol-v1",
    [11, 22, 33],
    "b" * 64,  # replace with the real canonical configuration SHA-256
    actor_id="experiment-operator",
    now=8,
)

registry.record_commitment(
    project.project_id,
    india_lab.organization_id,
    CommitmentKind.COMPUTE,
    "GPU allocation for approved evaluation",
    500,
    "GPU-hours",
    "2027-Q1",
    actor_id="project-lead",
    approvers=["finance-approver", "research-approver"],
    now=9,
    restrictions="Use only for this project's approved evaluation work",
)

assert registry.verify_audit_chain()
print(project.project_id, manifest.manifest_id)
```

## Run tests

```bash
pytest -q tests/test_global_collaboration.py
```

## Security and production boundary

This MVP is intentionally local and in-memory. Actor IDs and approver IDs are caller-supplied strings, **not authenticated identities**. The registry does not enforce permissions on remote systems, verify organizational affiliation, transfer files, run models, or move money. The audit chain is not tamper-proof if an attacker can rewrite both the events and their checkpoint.

Before real institutions or funds are onboarded, implement:
1. Persistent transactional storage and migrations.
2. Federated identity (OIDC/SAML), MFA, verified organization control, and scoped authorization.
3. Signed experiment manifests and artifact provenance.
4. Organization-operated nodes, data residency and export controls.
5. Independently protected audit checkpoints, backups, incident response, and security review.
6. Legal agreements for IP, publication, data processing, funding restrictions, and withdrawal.

See [ARK_GLOBAL_COLLABORATION.md](ARK_GLOBAL_COLLABORATION.md) for the complete architecture and phased roadmap.

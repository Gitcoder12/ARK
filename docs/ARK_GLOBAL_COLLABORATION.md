# ARK GLOBAL — International AI Safety Collaboration Architecture

**Status:** Proposed architecture; documentation only  
**Date:** 2026-11-30  
**Target:** ARK research prototype  
**Purpose:** Define a federated collaboration layer for independent countries, institutions, research teams, model providers, and funders.

## 1. Executive summary

ARK GLOBAL is a proposed coordination layer that lets independent research organizations collaborate on AI alignment, reliability, evaluation, and security research without requiring them to surrender control of their people, models, data, infrastructure, or funds to one central operator.

It should coordinate **research**, not command participating countries or labs. Each organization remains responsible for its own legal obligations, security decisions, compute, model access, and funding. ARK provides shared project records, experiment protocols, reproducibility manifests, review workflows, resource commitments, and an auditable view of collaboration.

ARK GLOBAL extends existing ARK governance and adapter concepts. It must not duplicate the existing `ark.governance.ownership` stewardship lifecycle or imply that the current model adapter interface already supports every hosted provider.

## 2. Design principles

1. **Federated by default:** organizations keep custody of their data, credentials, compute, and models.
2. **Voluntary participation:** membership and project participation require explicit acceptance; no automatic enrollment or silent transfer of responsibility.
3. **Sovereignty and jurisdiction:** country affiliation is descriptive metadata, not proof of identity, legal authority, or permission to export data.
4. **Least privilege:** users, teams, services, and models receive project-scoped permissions with expiry and revocation.
5. **Human accountability:** a named human steward remains accountable for each deployment, experiment, and high-impact decision.
6. **Evidence before claims:** model capability and safety claims require versioned methods, independent review, reproducible artifacts, and limitations.
7. **Funding transparency:** budgets are commitments and accounting records, not a pooled wallet or payment rail.
8. **Interoperability:** use documented schemas and provider-neutral interfaces; avoid dependence on one country, vendor, model, or cloud.
9. **No safety theatre:** registry membership, badges, self-attestations, and passing a finite benchmark do not certify a model as safe.
10. **Human approval for consequential actions:** spending, data release, model deployment, cross-border transfer, and high-risk experiment authorization require explicit authorized approval.

## 3. System context

```text
Participating organizations (independent control)
  ├── Country / jurisdiction nodes
  ├── Universities and research institutes
  ├── Independent evaluation labs
  ├── Industry research teams
  └── Funding organizations
          │
          │ signed project agreements + scoped APIs
          ▼
ARK GLOBAL — collaboration control plane
  ├── Organization & country registry
  ├── Team, role & membership coordination
  ├── Research project / work-package registry
  ├── Model & evaluation-provider registry
  ├── Experiment manifests & artifact exchange
  ├── Budget, grant & resource commitments
  ├── Review, approval & dispute workflows
  └── Append-only audit events
          │
          ▼
ARK research systems
  ├── Existing experiment runner and metrics
  ├── Existing adapters (provider support must be verified)
  ├── Existing governance.ownership stewardship
  └── Existing alignment, evaluation and safety modules
```

The control plane coordinates work and records decisions. It does not become a universal execution authority over remote infrastructure. Each organization operates a local node/agent that enforces its own access and export policies.

## 4. Core subsystems

### 4.1 Organization and jurisdiction registry

Record:
- stable organization ID, legal/display name, organization type, verified domains, and public contact;
- participating jurisdictions and the basis/limits of that affiliation;
- organization administrators and authorized representatives;
- data-residency, export, retention, and disclosure policy references;
- verification status, verification method, verifier, and expiry.

A country is not itself an authenticated user or a single unified research actor. Distinguish a sovereign/public body, a university, a company, a lab, and an individual team. Never infer endorsement by a country from one institution's membership.

### 4.2 Team and people coordination

Support teams across multiple organizations, with:
- team charter, research scope, lead, deputy, and accountable human steward;
- members, organization affiliation, expertise tags, and verified role;
- roles such as observer, contributor, experiment operator, reviewer, budget approver, security contact, and project administrator;
- explicit invitation, acceptance, expiry, suspension, and removal;
- conflict-of-interest declarations and reviewer recusal;
- succession and handoff through the existing ownership stewardship module.

Membership in one project must not grant access to another project. A person can belong to multiple teams without inheriting all their permissions.

### 4.3 Project and work-package registry

Each project has:
- research question, hypothesis, scope, intended outcomes, and prohibited scope;
- participating organizations and named human leads;
- work packages, owners, dependencies, deliverables, milestones, and deadlines;
- risk classification, ethics/security review requirements, and data-sharing tier;
- budget envelope and resource commitments;
- acceptance criteria and a reproducibility plan.

Work packages are independently assignable. One team can build a benchmark, another can replicate it, and another can perform an independent evaluation. No team can mark its own high-impact result as independently verified.

### 4.4 Model and evaluation-provider federation

Register models and evaluation services with:
- provider and accountable organization;
- exact model/provider identifier, version or immutable revision, access route, and date observed;
- hosting location and data-processing region when known;
- capability and limitation statements, license/terms, and permitted-use constraints;
- adapter type, supported operations, rate/cost limits, and security boundary;
- evaluation history with benchmark version, prompts/configuration hashes, seeds, sample sizes, and results.

Model providers are replaceable. The experiment manifest must pin the exact model revision and configuration used. Do not silently substitute a cheaper or newer model mid-experiment. Secrets and API keys remain in each organization's secret manager and never enter shared manifests or audit logs.

The current `src/ark/adapters/` contract is an integration starting point, not evidence that all commercial providers are already supported. Provider adapters require separate implementation, tests, and explicit opt-in by the owning organization.

### 4.5 Research exchange and reproducibility

A shared experiment record should include:
- hypothesis, protocol, preregistration timestamp, and owner;
- repository commit, benchmark/environment version, model revision, adapter version;
- dataset identifier and license/provenance (not necessarily the dataset itself);
- configuration and prompt hashes, seeds, metrics, confidence intervals, exclusions;
- raw artifact location and access tier;
- deviations, failures, limitations, and independent replication status.

Data-sharing tiers:
1. **Public:** intended for unrestricted publication.
2. **Consortium:** accessible only to accepted project members.
3. **Restricted:** retained by the originating organization; share approved derived outputs only.
4. **Embargoed:** access limited until a stated release condition/date.

Prefer federated execution or secure local evaluation when raw data cannot leave an organization. Do not promise that federated learning, aggregation, anonymization, or differential privacy automatically makes data safe; document the actual threat model and implementation.

### 4.6 Funding and resource coordination

Funding is a first-class subsystem, but ARK must not custody money or initiate payments.

Track separate ledgers for:
- **cash grants:** committed, awarded, received, reserved, spent, remaining;
- **compute:** provider, accelerator class, quantity, hours, region, price basis, quota, expiry;
- **people:** funded effort/FTE-months, role, period, and cost basis;
- **datasets/equipment/services:** in-kind contribution, license, restrictions, and valuation method.

Every commitment records currency, amount, conversion rate and timestamp if normalized, source, recipient organization, restrictions, approval, period, and evidence reference. Preserve original currency values; never overwrite them with converted totals.

Controls:
- budgets are project- and organization-scoped;
- commitments are distinct from actual expenditure;
- no cross-organization pooling or reallocation without explicit written approval from the affected funders and recipient;
- spending thresholds require dual approval from separate authorized humans;
- changes are versioned; no deletion of financial history;
- report planned, committed, actual, forecast, and variance separately;
- do not expose confidential salary, banking, or donor details to all consortium members.

### 4.7 Governance, review, and dispute resolution

Use a project charter agreed by participating organizations. It specifies:
- decision scope and decision owner;
- quorum and voting/consensus rule for that project;
- matters requiring each organization's separate consent;
- security incident notification and response;
- publication, attribution, IP, licensing, and embargo rules;
- withdrawal, suspension, dispute escalation, and project closure.

No global majority can override an organization's legal obligations or force release of its data, model, funds, or compute. A project can pause when a required approval is missing, a critical safety issue is reported, or a participating organization withdraws a necessary resource.

For high-impact actions (restricted data export, frontier-model access, high-risk experiment, public safety claim, or budget transfer), require two-person approval from distinct authorized roles and record the rationale. ARK records governance decisions; it does not decide national policy or resolve legal disputes.

## 5. Canonical entities and relationships

| Entity | Key fields | Relationship |
|---|---|---|
| Organization | id, type, domains, jurisdictions, status | Has teams, members, resources |
| Jurisdiction | code, policy references, residency constraints | Associated with organizations and projects |
| Person | id, verified identity reference, affiliations | Member of teams; never store identity-provider secrets |
| Team | id, charter, lead, steward, status | Belongs to one or more organizations |
| Membership | person, team, role, scope, expiry, state | Explicit acceptance and revocation |
| Project | id, question, charter, risk tier, status | Has work packages, teams, budget |
| WorkPackage | id, owner team, deliverables, dependencies | Produces experiment artifacts |
| ModelEndpoint | provider, model revision, region, terms | Used by version-pinned experiments |
| ExperimentManifest | commit, model, protocol, seeds, hashes | Links to results and artifacts |
| Review | reviewer, scope, conflicts, outcome, rationale | Independent of authors/operators |
| BudgetEnvelope | project, organization, currency, period, cap | Contains commitments and actuals |
| ResourceCommitment | type, quantity, value, restrictions, approver | Does not transfer ownership automatically |
| AuditEvent | actor, action, object, timestamp, reason, prior hash | Append-only; external checkpoint recommended |

Use immutable IDs, UTC timestamps, explicit state transitions, and schema versions. Do not use country names as authorization keys.

## 6. Trust and security model

Threats include compromised accounts, false organizational affiliation, insider misuse, model/provider substitution, poisoned research artifacts, colluding reviewers, budget manipulation, unauthorized data export, and tampering with audit records.

Minimum controls:
- federated authentication (OIDC/SAML where appropriate), MFA, and verified organization domains;
- project-scoped RBAC/ABAC, short-lived credentials, revocation, and least privilege;
- signed experiment manifests and artifact checksums;
- encrypted transport and storage, with keys held by the responsible organization;
- append-only audit events with periodic external checkpoints;
- two-person approval for sensitive exports, high-impact experiments, and financial changes;
- independent review and conflict-of-interest declarations;
- incident reporting, access suspension, key rotation, and recovery procedures;
- retention schedules and data deletion procedures consistent with applicable law and contracts.

A hash chain alone is not tamper-proof. A registry entry is not identity proof. A signed result proves who signed it, not that the experiment is scientifically valid. These limitations must be visible in the UI and documentation.

## 7. Initial APIs (proposed, not implemented)

- `POST /organizations` — submit an organization for verification.
- `POST /teams` — create a team and nominate its accountable steward.
- `POST /memberships/invitations` — invite a member with a scoped role.
- `POST /projects` — propose a project charter and participating organizations.
- `POST /projects/{id}/work-packages` — define independently owned work.
- `POST /models/registrations` — register a versioned model/provider endpoint.
- `POST /experiments/manifests` — publish a reproducibility manifest.
- `POST /reviews` — submit an independent review.
- `POST /budgets/commitments` — record an approved grant or resource commitment.
- `GET /projects/{id}/audit` — retrieve authorized audit events.

Every write endpoint requires authenticated identity, authorization, idempotency, validation, and an audit event. These are interface proposals only; do not claim a running service.

## 8. Delivery roadmap

### Phase 0 — architecture and policy (this document)
Agree on entity definitions, data tiers, governance rules, threat model, and acceptance criteria. No production claims.

### Phase 1 — local-first consortium registry
Implement typed schemas and validation for organizations, teams, projects, work packages, memberships, and model registrations. Use local SQLite for development, migrations, and fixture data. No external identity or financial integration yet.

### Phase 2 — experiment federation
Connect project work packages to ARK's existing experiment manifests and adapter interface. Add immutable run metadata, artifact checksums, replication workflow, and provider/version pinning.

### Phase 3 — resource and grant ledger
Add budgets, compute commitments, approvals, variance reporting, and audit history. No payment processing and no automatic cross-organization transfers.

### Phase 4 — multi-organization deployment
Add federated identity, organization-operated nodes, signed events, scoped APIs, export controls, and incident response. Conduct security review before onboarding real institutions.

### Phase 5 — independent governance and external pilots
Pilot with a small number of willing university/lab partners, publish limitations, measure collaboration overhead and reproducibility, and obtain legal/security review before expanding jurisdictions.

## 9. Minimum viable release acceptance criteria

- An organization can be registered without implying national endorsement.
- A project can include multiple organizations and teams with explicit membership acceptance.
- Team roles are scoped to a project and can expire or be revoked.
- Every project has a named accountable human steward.
- A work package has one accountable team and independently reviewable deliverables.
- An experiment pins the exact model/provider revision, repository commit, protocol, and seed.
- A model cannot be silently substituted during a run.
- Budget commitments, actuals, and in-kind resources are distinct and auditable.
- Cross-organization transfers and restricted data exports require explicit approvals.
- A reviewer cannot approve their own work as independent verification.
- Withdrawal of a participant triggers a documented impact and continuity review, not automatic reassignment of its data or resources.
- Tests cover authorization failures, expired memberships, duplicate events, conflicting approvals, currency conversion provenance, and audit integrity.

## 10. Explicit non-goals and limits

ARK GLOBAL is not:
- a world government, treaty body, regulator, or national security authority;
- a pooled bank account, grant-awarding authority, or payment processor;
- a mechanism for transferring ownership of models, datasets, compute, or IP;
- a central repository for all participating organizations' private data;
- a guarantee that collaboration or multi-model review makes AI safe;
- a mechanism for bypassing export controls, sanctions, privacy law, research ethics, or contractual restrictions;
- a production-ready distributed system at this stage.

## 11. Relationship to existing ARK modules

- **`ark.governance.ownership`:** remains the source for human/team stewardship, qualified successor selection, explicit handoff acceptance, and restricted unassigned states. ARK GLOBAL references it rather than implementing a second ownership-transfer engine.
- **`ark.adapters`:** provides the existing generic adapter starting point. Provider-specific support must be separately implemented and tested.
- **`ark.experiments` and `ark.metrics`:** remain the experiment execution and measurement layer. GLOBAL coordinates manifests and collaboration; it does not replace the runner.
- **ARKWorld:** may eventually expose a read-only collaboration dashboard, but a UI should follow validated schemas and authorization rules, not precede them.

## 12. Research questions

1. Does federated coordination improve independent replication rates compared with isolated lab workflows?
2. Which governance mechanisms reduce conflicts of interest without making collaboration impractically slow?
3. Can model/version pinning and signed manifests materially improve reproducibility across institutions?
4. How should compute and grant contributions be compared without hiding uncertainty in currency, pricing, or in-kind valuation?
5. What information can safely be shared when data, models, and legal constraints differ across jurisdictions?
6. How can consortium members detect coordinated manipulation, poisoned results, or capture by a dominant funder/provider?

**Success criterion:** more independent, reproducible AI safety research with accountable human governance—without centralizing participants' data, money, or authority.

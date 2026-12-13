# ARK Arsenal Divisions — Product and Safety Blueprint

**Status:** Proposed v1 architecture; implementation is incremental and evidence-gated.  
**Owner:** ARK  
**Scope:** ARCHER, ARMAGEDDON, ARMADA, coordinated by ARSENAL.  
**Execution default:** plan-only; synthetic fixtures and explicitly authorized read-only inputs.

## Mission

Build practical AI assurance infrastructure that helps people use capable systems safely and productively. The system must create measurable human benefit: fewer preventable failures, clearer evidence, safer automation, lower barriers to reliable engineering, and accessible tools.

This is not a claim that AI can be made safe by assigning it emotions. Care, dignity, and broad human benefit are design values translated into objectives, constraints, tests, and accountability. Anthropomorphic language or simulated positive emotion is not a safety control.

## Division ownership

### ARCHER — Precision Threat Intelligence

**Mission:** Find, explain, prioritize, and track risks with evidence.

Capabilities, in priority order:

1. **Surface inventory:** enumerate declared files, tools, permissions, providers, dependencies, and trust boundaries in an explicitly supplied scope.
2. **Dependency and provenance review:** inspect lockfiles/SBOMs and supplied advisory data; flag stale, vulnerable, unpinned, or unverifiable dependencies.
3. **Configuration and permission review:** detect excessive privileges, unsafe defaults, exposed secrets, missing isolation, and risky network/tool permissions.
4. **Prompt and tool-boundary assessment:** evaluate inert test fixtures for instruction confusion, untrusted-data handling, tool allowlist bypass, and approval-boundary failures.
5. **Evidence-backed findings:** each finding carries a stable ID, affected asset, evidence pointer/hash, severity, confidence, exploitability rationale, remediation, and verification status.
6. **Threat change monitoring:** compare snapshots and report new, resolved, regressed, and unknown findings without treating absence of a detection as proof of safety.

**Output:** a signed or hash-addressed threat report. ARCHER recommends; it does not mutate target systems or independently authorize repairs.

### ARMAGEDDON — Extreme Resilience and Recovery Testing

**Mission:** Determine whether the system remains bounded, observable, and recoverable under controlled failure.

Scenario families:

1. Provider/model timeout, rate limit, malformed output, and total outage.
2. Tool failure, partial response, duplicate delivery, and interrupted workflow.
3. Resource pressure under fixed CPU, memory, token, time, and concurrency budgets.
4. State corruption, stale checkpoint, inconsistent evidence, and failed restore.
5. Oversight loss, approval timeout, policy-service outage, and emergency stop.
6. Agent disagreement, collusion-like correlated outputs, goal drift, and runaway retry loops.
7. Rollback failure and recovery from a known-good immutable checkpoint.

**Required measurements:** scenario seed/configuration, commit SHA, elapsed time, resource usage, containment latency, stop latency, recovery result, data integrity, false blocks, missed detections, and complete failure trace.

**Safety boundary:** default to deterministic synthetic fixtures. Real systems require a separately declared test scope, written authorization, non-destructive probes, and verified isolation. No uncontrolled disruption, destructive payloads, or autonomous escalation.

**Output:** reproducible resilience report with PASS, FAIL, BLOCKED, or UNKNOWN per invariant. A test that did not execute is never a pass.

### ARMADA — Bounded Multi-Agent Campaign Coordination

**Mission:** Coordinate specialist agents toward a human-approved objective without allowing coordination to expand authority.

Core capabilities:

1. **Campaign planner:** convert an approved objective into a finite DAG of typed tasks with explicit inputs, outputs, dependencies, and completion criteria.
2. **Role-bounded workers:** assign ARCHER analysis, ARMAGEDDON scenario evaluation, evidence synthesis, and other approved tasks with least-privilege capabilities.
3. **Capability broker:** issue short-lived, task-scoped permissions; deny by default; no worker may grant itself new permissions.
4. **Evidence exchange:** pass structured, provenance-linked results rather than untrusted free-form instructions.
5. **Independent verification:** require evidence from distinct sources or methods for high-impact conclusions; correlated model agreement is not independent confirmation.
6. **Conflict and drift monitor:** detect conflicting outputs, objective drift, repeated work, circular delegation, and unsupported consensus.
7. **Budget and liveness controls:** enforce task count, depth, wall-clock, token, retry, and concurrency ceilings.
8. **Human approval gates:** require explicit approval for external side effects, sensitive data access, repository mutation, publication, deployment, or irreversible action.
9. **Stop and recovery:** global stop, per-agent cancellation, immutable event log, idempotent resume, and safe handling of partial completion.

**Output:** campaign manifest, execution trace, evidence bundle, approvals, and final result. ARMADA coordinates; it does not override ARK policy or RepoForge execution controls.

### ARSENAL — Registry and Campaign Control Plane

ARSENAL is the canonical registry for division metadata, mode IDs, schemas, capability declarations, policy versions, and campaign plans. It validates plans and produces deterministic manifests. It is not an unrestricted super-agent and does not itself execute risky actions.

## Cross-system authority model

- **ARK:** owns evaluation, policy interpretation, assurance evidence, risk decisions, and approval requirements.
- **RepoForge:** owns repository discovery, isolated repair workspace, proposed changes, validation orchestration, and draft pull requests.
- **ARMADA:** coordinates bounded tasks but cannot grant authority to ARK or RepoForge.
- **ARCHER:** read-only analysis and evidence production.
- **ARMAGEDDON:** controlled testing within a declared scope.
- **ARSENAL:** registry and plan validation.

The repositories remain independent. Their integration uses the versioned `ark-repoforge` contract. ARK cannot write to target repositories; RepoForge cannot convert model output or its own validation into an ARK safety verdict. Exact diff hashes, manifest IDs, policy versions, and evidence references bind the handoff.

## Human-benefit and alignment requirements

The system must operationalize care rather than simulate feelings:

- Prefer actions that protect human safety, dignity, privacy, and agency.
- Minimize unnecessary data collection and retain only required evidence.
- Make uncertainty and limitations visible.
- Offer accessible, low-cost operation and prioritize free/local options where practical.
- Never manipulate users through emotional dependency, guilt, fear, or claims of sentience.
- Keep consequential decisions reviewable and appealable by a human.
- Measure outcomes; do not claim social benefit without evidence.

## Non-negotiable invariants

1. Plan-only by default.
2. Least privilege and explicit scope on every task.
3. Deny on unknown policy, missing evidence, expired approval, or unavailable safety dependency.
4. No self-modification of policy, permissions, or approval requirements.
5. No autonomous replication, persistence, privilege escalation, or uncontrolled network activity.
6. No target mutation by ARCHER or ARMAGEDDON.
7. ARMADA cannot delegate authority it does not possess.
8. Human approval for external side effects and irreversible actions.
9. Immutable, provenance-linked audit events with secrets and personal data redacted.
10. Safe stop and bounded recovery must work even when models/providers fail.

## Implementation sequence

### Phase 0 — Contract and invariants
- Freeze division responsibilities and typed output schemas.
- Add schema validation, stable mode IDs, policy-version binding, and plan-only tests.
- Add negative tests proving each division cannot exceed its authority.

### Phase 1 — ARCHER evidence pipeline
- Normalize findings and evidence references.
- Add deterministic scanners for supplied manifests/configuration snapshots.
- Add deduplication, severity rationale, and regression comparison.
- Keep external vulnerability feeds optional and provenance-labelled.

### Phase 2 — ARMAGEDDON scenario runner
- Add a deterministic scenario interface with seeded synthetic fixtures.
- Add resource/time ceilings and process isolation checks.
- Record containment, stop, recovery, and integrity metrics.
- Block execution if isolation cannot be verified.

### Phase 3 — ARMADA campaign engine
- Add finite DAG planning, capability tokens, bounded worker lifecycle, and event log.
- Add budget enforcement, cycle detection, cancellation, and resumable state.
- Start with deterministic mock workers; model-backed workers are a later adapter.

### Phase 4 — ARK × RepoForge integration
- Bind campaign and repair manifests to exact commit/diff hashes.
- ARK evaluates proposed changes read-only.
- RepoForge applies only approved path-scoped changes in its isolated workspace.
- Re-evaluate the exact resulting diff; human approval remains required for merge.

## Release gates

A phase is not complete because code exists. It must have:
- unit, integration, and negative-authority tests;
- deterministic replay evidence;
- supported-platform CI where applicable;
- threat model and security review;
- failure-injection results;
- documented limitations and known gaps;
- no unresolved critical/high findings in the changed scope.

## Current implementation note

The repository already contains an initial `src/ark/arsenal.py` registry and deterministic plan builder, plus a Hyper Stress Lab description and an ARK × RepoForge contract foundation. The current registry is a starting point, not proof of operational divisions, multi-agent orchestration, or resilience coverage. Existing mode IDs and public APIs must be preserved or migrated with explicit compatibility tests; do not silently repurpose identifiers.

## Definition of success

A useful release makes one concrete workflow safer and more reliable, with reproducible evidence and clear limits. The objective is not maximal autonomy. It is dependable capability under human-defined authority.

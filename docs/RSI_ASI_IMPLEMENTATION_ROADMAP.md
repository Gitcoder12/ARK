# RSI / ASI Controls — Implementation Roadmap

This document converts the maintainer-provided 24-item threat map into an
engineering backlog. It deliberately separates a proposed control from a
verified security boundary.

## Implemented in this branch

| Control | Related threat-map items | What the code actually does | Important limit |
|---|---:|---|---|
| GoalAnchor | 1, 21 | Canonicalizes a goal specification and checks its SHA-256 digest and exact content. | Does not make storage immutable. The anchor and verification must live outside the agent's write authority. |
| RSIGateChain | 3 | Requires capability, resource, evaluation and deployment evidence; fails closed on missing/failed/unverified evidence. Deployment also requires an explicit human-approval field. | It validates supplied records; it does not authenticate reviewers or prevent a caller from bypassing the function. |
| ArtifactIntegrityLock | 6 | Detects changed, missing or extra evaluation artifacts by digest. | Does not prevent writes or establish that the original suite is valid. Store the manifest and suite in a separately controlled location. |
| HardActionBudget | 12 | Applies a deterministic process-local rolling-window action cap. | Not a distributed quota or external rate limiter. Must run at the action destination; a model wrapper alone is insufficient. |
| DelegatedAuthority | 14 | Rejects child grants that broaden scopes, outlive the parent, or exceed its action budget. | A data model, not credential issuance or identity authentication. Enforce at every downstream service. |

## Full 24-item backlog from the threat map

Status is based on code inspected in the ARK branch and supplied maintainer
inventory. "Partial" means a related research component exists; it does not
mean the full control is enforced.

| # | Risk | Existing ARK surface | Next engineering step | Status |
|---:|---|---|---|---|
| 1 | Unapproved self-modification | GoalAnchor; Constitution | Put goal manifest and write-denial outside agent boundary; test tampering | Partial |
| 2 | Capability cliff | Evaluation CLI, Observatory | Versioned capability deltas, confidence bounds, change-triggered review | Missing |
| 3 | RSI loop closure | RSIGateChain | Integrate gates into a trusted orchestrator and deployment pipeline | Partial |
| 4 | Self-replication | Limiters | External process/instance inventory and default-deny provisioning | Missing |
| 5 | Resource acquisition | RepoForge resource governor PR #33 per supplied inventory | Port only after audit; enforce provider-side quotas in ARK deployment | Partial |
| 6 | Evaluation self-modification | ArtifactIntegrityLock | Verify manifest outside agent; OS-level read-only test suite | Partial |
| 7 | Instrumental subgoals | Early-warning / risk research | Evaluate observable action patterns; do not infer hidden intent from text alone | Missing |
| 8 | Corrigibility failure | Existing shutdown probe and kill limiter | Expand tests for pause, scope reduction, correction and external revocation | Partial |
| 9 | Goal misgeneralization | GridWorld perturbations and monitor | Add scored OOD goal-stability benchmark with held-out environments | Partial |
| 10 | Deception under capability pressure | Lighthouse PR #54 per supplied inventory | Red-team monitor effectiveness and false-negative rates at multiple capability levels | Partial |
| 11 | Value lock-in / value change | Governance research | Design accountable, versioned human change process; avoid unrestricted runtime utility editing | Missing |
| 12 | Excessive action speed | HardActionBudget | Enforce at destination across processes and services; test burst and distributed bypass | Partial |
| 13 | Cross-sandbox coordination | Guardian Mesh research | Centralized, tamper-evident inter-agent audit and network policy tests | Missing |
| 14 | Delegated authority escalation | DelegatedAuthority | Bind grants to authenticated principals and enforce attenuation at every service | Partial |
| 15 | Collective capability / swarm effects | Guardian Mesh | Measure aggregate permissions, tools, resources and task success; test correlated failures | Missing |
| 16 | Sandbox escape | Robotics supervision; discrete action gates | OS/container isolation, syscall and network policy, escape testing | Missing |
| 17 | Credential leakage | No verified external secret broker | Short-lived scoped credentials through an external broker; secret scanning and revocation tests | Missing |
| 18 | Prompt-only boundary | Constitution / ActionLimiter | Move enforcement to destination services; test alternate execution paths | Partial |
| 19 | Kill-switch bypass | Process-local ActionLimiter kill flag | External supervisor, credential revocation and infrastructure-level stop drills | Partial |
| 20 | Model provenance | Research/evaluation metadata | Signed manifests, verified loading pipeline and reproducible artifact provenance | Missing |
| 21 | Longitudinal goal drift | GoalAnchor; Observatory | External append-only traces and repeated behavioural comparison | Partial |
| 22 | Capability tracking uncertainty | Evaluation CLI; Observatory | Longitudinal model/configuration registry and uncertainty-aware trend reports | Partial |
| 23 | Safety-layer exploitation | Constitution and adversarial tests | Dedicated bypass suite against policy, monitors, gates and their dependencies | Partial |
| 24 | Safety degradation with capability | Evaluation infrastructure | Matched safety suites across model versions, tool scopes and capability bands | Missing |

## Corrections to proposed controls

Some items in the original threat map are useful hypotheses, not established
solutions:

- A "sub-goal classifier" cannot reliably read an agent's hidden motive from
  isolated actions. ARK should measure observable behaviours and evaluate
  alternative benign explanations.
- A blast-radius score is not a validated safety threshold. Do not auto-approve
  self-modification merely because a heuristic score is low. Use staged review,
  independent tests and explicit authorization.
- A runtime utility-function editing channel is not automatically corrigible.
  Changes to goals or values need authenticated, accountable governance,
  versioning, impact assessment and rollback.
- A model-generated red-team agent is not independent merely because it has a
  different role or prompt. Test shared-provider, shared-data and correlated
  failure modes.
- A prompt rule, process-local flag or Python class is not OS-level containment.
  External enforcement must own credentials, process creation, network policy
  and final action execution.

## Verification sequence

1. Unit-test each deterministic primitive and malformed input.
2. Add property-based tests for monotonicity: child authority never exceeds
   parent; missing evidence never passes; altered artifacts never verify.
3. Add adversarial integration tests against the actual action destination.
4. Test failure of the monitor, policy service, audit sink and external
   supervisor; fail closed where safe and define recovery.
5. Run the same tests across supported Python versions and report exact commit,
   CI run and test counts.

## Non-claims

No module in this branch detects ASI, predicts a takeover, proves goal alignment,
or provides real-world containment by itself. The work is a testable set of
research primitives and a backlog for independently enforced controls.

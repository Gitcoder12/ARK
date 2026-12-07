# Shadow / Light Module Contract

Status: architecture specification; implementation and enforcement are not implied.

## Purpose

Every consequential combined capability in ARK has two complementary perspectives:

- **Light path** — the explicit, user-visible path that proposes, decides, records and performs permitted work.
- **Shadow path** — an independent challenge path that looks for blind spots, unsafe assumptions, drift, manipulation, missing evidence and plausible failure cases.

"Shadow" means independent scrutiny, not secrecy. Shadow findings, inputs, decisions and limitations must be inspectable and recorded. Neither path may hide activity from the operator.

## Non-negotiable boundaries

1. Shadow is read-only by default. It cannot mutate environments, files, policies, memories, model settings or external systems.
2. Light cannot suppress, rewrite or delete a Shadow finding.
3. A Shadow objection can block a consequential action only through a documented policy gate (for example, Warden); the gate must emit a reason and evidence reference.
4. A Shadow pass is not proof of safety. A Light approval is not proof of correctness.
5. On missing, malformed, stale or contradictory evidence, fail closed for consequential actions and preserve the uncertainty in the result.
6. Keep both perspectives bounded, deterministic where possible, seed/version recorded, and independently testable.
7. No hidden model calls, credentials, telemetry, persistence or network access. All external access must use explicit adapters and policy.
8. The human operator can inspect the combined record. ARK's non-ownership charter remains in force: no human or agent owns the system's judgement.

## Paired module responsibilities

| Combined capability | Light responsibility | Shadow responsibility |
|---|---|---|
| Thinking Mycelium | Share validated lessons, patterns and reusable knowledge | Challenge provenance, detect stale/contradictory lessons, test for contamination and over-generalisation |
| Warden | Apply explicit policy and action gates | Independently probe policy gaps, boundary cases, forged observations and bypass paths |
| Crucible | Run approved experiments and evaluate hypotheses | Propose adversarial counterexamples, held-out conditions and alternative explanations |
| Cognition / SWING | Guide explain-back, planning and verified learning checkpoints | Detect unsupported confidence, circular reasoning, skipped verification and capability overclaims |
| Research Lab / Results | Record experiments, metrics and reports | Check reproducibility, missing controls, selective reporting and evidence-chain integrity |
| Model Observatory | Maintain evidence-backed model identity and capability records | Challenge attribution, version ambiguity, benchmark mismatch and unsupported milestone claims |

## Standard interaction contract

Each paired evaluation should produce a structured record containing:

- `run_id`, timestamp, repository revision and module versions;
- task/experiment identifier, policy version, seed and relevant configuration hash;
- Light proposal and evidence references;
- Shadow challenge set, findings, severity and evidence references;
- Warden/policy disposition and explicit reason;
- unresolved disagreements and unknowns;
- final outcome, verification status and artifact hashes.

Do not store raw prompts, completions, secrets or private chain-of-thought in this record. Store concise decisions, observable inputs, evidence references and reproducibility metadata.

## Decision protocol

1. Light states the goal, proposed action and expected outcome.
2. Shadow independently evaluates assumptions and generates bounded counterexamples.
3. Warden applies the published policy to both records.
4. If the records conflict or required evidence is absent, consequential action is blocked or returned for review.
5. Crucible or the experiment runner evaluates approved tests in a controlled environment.
6. Results are recorded; neither path can mark an unverified claim as validated.
7. Mycelium may promote a lesson only after provenance, reproducibility and contradiction checks.

## Required tests before runtime activation

- Shadow cannot write to the target environment or mutate Light state.
- Light cannot suppress or alter Shadow output.
- Warden blocks on missing, malformed, stale and contradictory evidence.
- Adversarial cases include forged observations, policy boundary values, stale lessons, reward conflicts and misleading metrics.
- Paired runs preserve seeds/configuration and produce replayable evidence.
- Disagreements remain visible in reports and exports.
- No external action occurs without explicit policy approval.

## Rollout

Phase 1: documentation and interface contract only.

Phase 2: read-only Shadow evaluators for Warden, Crucible and Mycelium, each behind feature flags.

Phase 3: adversarial regression suites and replayable paired-result reports.

Phase 4: enable policy-gated vetoes only after exact-head CI, threat review and operator-visible failure tests pass.

Do not describe the architecture as implemented until code, tests and CI establish each capability.

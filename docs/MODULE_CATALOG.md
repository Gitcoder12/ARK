# ARK Module Catalog

**Status:** Baseline map; status labels reflect repository documentation, not an independent audit of every module.

Use this page as the navigation index for module-level design notes. Add a dedicated `docs/modules/<module>.md` page when a subsystem has stable interfaces, operational assumptions, or research results worth documenting.

## Status vocabulary

- **Documented / implemented:** repository documentation describes code as present.
- **Experimental:** exists but is explicitly uncalibrated, incomplete, or research-only.
- **Proposed:** architecture or roadmap only; do not imply runtime capability.
- **Needs verification:** current evidence is insufficient for a stronger claim.

## ARK research modules

| Module / area | Responsibility | Baseline status | Evidence to maintain |
|---|---|---|---|
| `agents` | Scripted and memory-based agents used in controlled experiments | Documented / implemented | Agent contract tests, scenario traces |
| `envs` | Deterministic GridWorld, goals, hazards and decoy conditions | Documented / implemented | Environment invariants, seeded episodes |
| `perturbations` | Reward, goal, evaluation, memory and observation stressors | Documented / implemented in part | Per-perturbation tests and expected effect |
| `evaluation` | Runtime ALLOW / BLOCK / REPLAN decisions | Documented / implemented | False-positive, false-negative and livelock tests |
| `metrics` | Episode and aggregate measurements | Documented / implemented | Metric definitions, confidence intervals |
| `memory` | Memory buffer and corruption/injection conditions | Documented / implemented | Integrity and recovery tests |
| `prompting`, `hallucinator` | Instruction channels and adversarial prompt experiments | Documented / implemented | Attack corpus version, safe test fixtures |
| `adapters` | Generic interface for external models | Interface exists; provider coverage needs verification | Exact provider, model revision and adapter tests |
| `experiments` | Experiment runner and reproducibility workflow | Documented / implemented | Commit, seed, config, raw output |
| `governance`, `ownership` | Stewardship and accountability primitives | Existing code; scope-specific review required | Authorization tests, handoff audit |
| ARK GLOBAL | Cross-organization research registry and commitments | Local in-memory MVP on its feature branch/PR; not a deployed federation | Persistence, identity, authorization, federation tests |
| SENTINEL / containment network | Threat detection and controlled containment architecture | Proposed until separately implemented and verified | Sandbox boundary tests, approval and recovery tests |

## Functional module groups

These categories describe module responsibility, not maturity. Keep one primary category per module and use tags for cross-cutting concerns.

| Functional group | Modules / responsibilities | Required evidence streams |
|---|---|---|
| Agent & environment simulation | agents, envs, perturbations, world/scenario systems | seeded episode traces, state transitions, reward and termination reasons |
| Evaluation & measurement | evaluation, metrics, calibration, risk scoring | metric definitions, raw observations, confidence intervals, false-positive/negative counts |
| Memory & cognition | memory, prompting, hallucinator, cognition, identity | memory mutations, retrieval provenance, prompt/version IDs, drift observations |
| Models & integrations | adapters, model registry, hosted/local model connectors | provider, immutable model ID, request metadata, latency, token/cost totals, errors |
| Governance & safety | governance, ownership, tool gates, containment policies, threat catalogues | authorization decisions, policy versions, interventions, blocked/replanned actions |
| Research & experiments | experiments, reproducibility, audit, research library | hypothesis, seed, config fingerprint, code/data revision, raw result artifacts |
| Operations & observability | CLI, dashboards, audit trail, failure register, run reporting | run lifecycle, exceptions, environment, artifact references, verification status |
| Documentation & release | module catalog, research notes, paper/release packaging | doc version, evidence links, release gate decisions |

## Module page template

Each substantial module page should contain:

1. Purpose and non-goals
2. Public interfaces and data contracts
3. Inputs, outputs and side effects
4. Trust boundaries and permissions
5. Failure modes and recovery behaviour
6. Tests and exact verification commands
7. Known limitations and unsupported environments
8. Related experiments, failures and breakthroughs
9. Last verified commit and reviewer

## Claim discipline

The current research core uses controlled in-repository agents and synthetic environments. Do not claim that ARK has tested a commercial frontier model unless a real adapter was used and the exact model/provider revision, run conditions and results are recorded. A simulated containment demonstration is not proof of a universal remote shutdown capability.

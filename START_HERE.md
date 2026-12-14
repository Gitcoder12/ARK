# ARK — Start Here

ARK is an empirical research framework for evaluating agent behaviour under goal, reward, memory, instruction and environment perturbations. It is a research prototype, not a production safety guarantee.

## Navigation

Use this page as the single entry point. Navigate by **system and responsibility**, not by alphabetical filename lists. Each section points to the canonical code, tests, UI, and research records. Keep this map concise and update it when a module moves; do not create a new index document for every feature.

| Section | What belongs here | Primary locations |
|---|---|---|
| **Core & Environments** | Agent interfaces, GridWorld, state and action models | `src/ark/agents/`, `src/ark/envs/` |
| **Evaluation & Safety** | Runtime decisions, monitors, adversarial evaluation, metrics | `src/ark/evaluation/`, `src/ark/metrics/` |
| **Alignment & Governance** | Alignment primitives, governance, authority boundaries | `src/ark/alignment/`, `src/ark/governance/` |
| **Warden & Crucible** | Safety decision audit, verified incident intake, adversarial trials | `src/ark/warden.py`, `src/ark/crucible.py`, `tests/test_warden_crucible.py` |
| **Learning & Mycelium** | Candidate lessons, validation evidence, provenance and contradictions | `src/ark/learning/` |
| **Models** | Model discovery, adapters, model evaluation and model UI | `src/ark/adapters/`, `src/ark/model_discovery.py`, `src/ark/model_dashboard.py`, `pages/6_Models_Box.py` |
| **Experiments & Research** | Experiment runners, perturbations, research modules and reproducible findings | `src/ark/experiments/`, `src/ark/perturbations/`, `src/ark/research/`, `examples/` |
| **Singularity Observatory** | Evidence-based study of capability acceleration, recursive improvement, autonomy, control gaps and societal impact | Research scope described below; no inevitability claims |
| **Interfaces & Demonstrations** | ARKWorld pages, dashboards and runnable demos | `pages/`, `arkworld.py`, `app.py` |
| **Evidence & Operations** | Results, datasets, configurations, setup and contributor workflow | `docs/`, `data/`, `configs/`, `tests/` |

## First five minutes

1. Read [README.md](README.md) for scope, current capabilities and limitations.
2. Read [docs/HANDOFF.md](docs/HANDOFF.md) for engineering state.
3. Read [docs/research-plan.md](docs/research-plan.md) for research priorities.
4. Read [docs/RESULTS.md](docs/RESULTS.md) for benchmark evidence and caveats.
5. Read [docs/CONSTITUTION.md](docs/CONSTITUTION.md) for governance principles.
6. Open the **Models** section above when working with model catalogues or evaluations.

## Module map and ownership boundaries

| Area | Responsibility |
|---|---|
| `src/ark/agents/` | Baseline and research agents |
| `src/ark/envs/` | Deterministic environments and ground truth |
| `src/ark/evaluation/` | Runtime evaluation and action decisions |
| `src/ark/alignment/`, `src/ark/governance/` | Alignment and governance primitives |
| `src/ark/adapters/` | Generic external-model adapter interface |
| `src/ark/experiments/`, `src/ark/metrics/` | Experiment runners and measurements |
| `src/ark/memory/`, `src/ark/perturbations/` | Memory and stress conditions |
| `tests/` | Regression and integration tests |
| `examples/` | Runnable research demonstrations |
| `pages/` | Streamlit research and demo pages |
| `docs/` | Research plans, architecture and contributor guides |
| `data/`, `configs/` | Versioned non-secret research data and policy examples |

Start new package code under `src/ark/`. Keep experiments in `examples/` and temporary work in `playground/`; do not add loose Python modules to the repository root.

## Warden + Crucible operating path

The existing safety authority decides first. Warden records that decision and accepts only independently evidenced incidents as **candidate** lessons. Crucible runs adversarial suites and submits distinct, independent validation trials. Thinking Mycelium tracks candidate, validated and rejected lessons.

```python
from ark.learning import ThinkingMycelium, Evidence
from ark.warden import Warden
from ark.crucible import Crucible

mycelium = ThinkingMycelium(enabled=True, minimum_trials=3, minimum_success_rate=0.8)
warden = Warden(mycelium)
crucible = Crucible()

# Record an existing authority's decision; Warden does not decide or override.
warden.record_decision(
    decision_id="episode-7/action-3",
    authority="SafetyMonitor",
    decision="BLOCK",
    reason="proposed action enters hazard",
    subject_ref="episode-7",
)

# Run adversarial evaluation. A pass is limited to the cases actually tested.
report = crucible.run_monitor_suite()
print(report.passed, report.bypasses, report.interpretation)

# A verified incident may create a candidate; it is not automatically validated.
failure, candidate = warden.record_verified_failure(
    module="robotics",
    category="collision",
    summary="unexpected contact",
    root_cause="obstacle map was stale",
    evidence_ref="sensor-log:episode-7",
    provenance="independent sensor log",
    scope=("robotics", "warden"),
)

# Validation requires new, independent evidence for each distinct trial.
lesson = Crucible.validate_lesson(
    mycelium,
    candidate.lesson_id,
    passed=True,
    independent_evidence=Evidence(
        "trial:isolated-run-001", "isolated-regression-suite", "supports",
        independent=True,
    ),
)
```

Do not count one suite run as multiple independent trials. A passing adversarial suite does not itself promote a lesson. Existing monitors, policies, limiters and supervisors remain authoritative. Validated Mycelium lessons are advisory only.

**Current limits:** Mycelium storage is in-memory; Warden and Crucible are explicit adapters, not automatic hooks into every ARK runtime. This integration does not provide durable audit storage, cross-process propagation, hardware-in-the-loop coverage, or policy mutation. Export audit data before process exit when retention is needed.

## Singularity Observatory — research scope

ARK treats the technological singularity as a **scenario to investigate**, not a guaranteed event or a date to predict. The Observatory should collect evidence across these dimensions:

1. **Capability acceleration:** measured improvement rates across reasoning, coding, science, planning and real-world task performance.
2. **Recursive improvement:** whether systems can reliably improve the tools, models or research processes used to build their next versions; measure gains against independent baselines.
3. **Autonomy and reach:** task duration, tool access, delegation depth, replication, resource acquisition and ability to act without continuous human intervention.
4. **Control and alignment gap:** capability growth compared with oversight, interpretability, containment, evaluation coverage and recovery effectiveness.
5. **Compute and infrastructure:** compute availability, energy, data-centre capacity, chip supply, networking and concentration of critical infrastructure.
6. **Economic and societal effects:** labour substitution and augmentation, productivity distribution, access, security externalities and institutional readiness.
7. **Uncertainty and competing scenarios:** gradual progress, capability plateaus, discontinuous advances, controlled acceleration and loss-of-control scenarios.

Every claim must carry source, date, measurement method, uncertainty and confidence. Separate demonstrated capabilities from forecasts, simulations and speculation. Do not collapse AGI, superintelligence, recursive self-improvement and the singularity into one interchangeable label.

**ARK's role:** evaluate agent behaviour, oversight and safety under increasingly capable scenarios. It does not certify that a singularity is near, inevitable or already underway. A future Observatory implementation should be read-only and evidence-led; it must not grant agents new permissions or change safety policy.

## Important implementation boundaries

- `src/ark/adapters/` defines a generic adapter contract; it is not yet a plug-and-play catalogue of hosted providers or an integrated live-model benchmark runner.
- ARKCheck, Navigator, Magnifier and Defensive Staller in architecture documents are proposals unless their runtime implementation and tests are present.
- The default benchmark runner uses controlled in-repository agents. Do not describe results as tests of current commercial frontier models unless a real adapter was used and its exact model/version is recorded.
- Research catalogues and scenario studies do not constitute production safety guarantees.

## Safe contribution workflow

1. Choose one issue or research question.
2. Read its implementation and tests first.
3. Add a failing regression test.
4. Make the smallest coherent change.
5. Run `ruff check src tests pages`, `python -m compileall -q src pages`, and `pytest tests -v --strict-markers`.
6. Record seeds, commands, exact results and limitations.
7. Open one focused PR; never merge unrelated feature stacks together.

## Branch policy

- `main` is the only stable integration baseline.
- `feat/<short-name>` — one feature per PR.
- `fix/<short-name>` — one bug fix per PR.
- `docs/<short-name>` — documentation-only work.
- Keep branches that back open PRs.
- After merge, verify the merge commit and main CI before deleting the source branch.
- Compare orphan branches with `main` and preserve unique work before deleting.
- Avoid permanent parallel integration branches, duplicate documentation branches and branch-per-file changes.

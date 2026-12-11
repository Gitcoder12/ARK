# RSI / ASI Risk and Mitigation Atlas

**Status:** research catalog, not a runtime safety gate or safety certification.

The atlas gives ARK one structured place to track failure modes associated with
recursive self-improvement (RSI), increasingly autonomous systems, and possible
advanced/superintelligent AI (ASI). It records the failure mechanism, why it
matters, candidate mitigations, limitations, ARK research coverage, an experiment
idea, unresolved questions, and supporting sources.

## Scope and epistemic rules

- This is an expandable taxonomy, not a claim that every possible failure has
  been enumerated.
- A candidate mitigation is not a proven solution. Every defence has assumptions,
  failure modes and residual risk.
- Evidence labels distinguish demonstrated/observed patterns, documented
  concerns, plausible hypotheses, and systemic/governance risks. They are not
  probability estimates.
- ARK coverage labels describe research surfaces and proposed experiments. They
  do not prove real-world prevention, provider integration or enforcement.
- A passing unit test validates catalog integrity and query behaviour only. It
  does not validate a mitigation against a capable adversary.
- The atlas deliberately includes non-technical risks: incentives, governance,
  human oversight, concentration of power and cross-organisation coordination.

## Querying the atlas

```python
from ark.observatory.rsi_asi_atlas import (
    RISKS,
    get_problem,
    problems_for_phase,
    search_problems,
    validate_atlas,
)

assert validate_atlas() == ()

# All RSI-relevant entries, including shared RSI/ASI risks.
rsi_risks = problems_for_phase("RSI")

# ASI-relevant entries, including shared risks.
asi_risks = problems_for_phase("ASI")

# Search titles, categories, failure descriptions and candidate mitigations.
deception_risks = search_problems("deception")

# Retrieve a stable record.
shutdown = get_problem("shutdown_resistance")
print(shutdown.candidate_mitigations)
print(shutdown.mitigation_limitations)
```

## Coverage meanings

| Coverage | Meaning |
|---|---|
| `existing_research_surface` | An ARK research/benchmark surface exists that can support an experiment. It is not proof of effective protection. |
| `partial` | Some relevant research components exist, but coverage is incomplete or enforcement is unverified. |
| `proposed` | A future ARK experiment or control is suggested; it is not implemented. |
| `out_of_scope` | ARK currently makes no implementation claim for this problem. |

## Defence-in-depth model

The atlas groups candidate mitigations into complementary layers:

1. **Specification and alignment:** explicit objectives, rights/invariants,
   uncertainty, abstention and goal-integrity tests.
2. **Capability and behavioural evaluation:** capability thresholds,
   adversarial tests, held-out tasks, long-horizon evaluations and repeated
   version-specific testing.
3. **Independent oversight:** diverse monitors, deterministic checks,
   human review, minority reports, monitor-health checks and red-teaming of
   the evaluators.
4. **External containment:** least privilege, isolated execution, network
   segmentation, hard quotas, credential revocation and independently
   administered stop controls.
5. **Change and supply-chain integrity:** signed artifacts, provenance,
   reproducible builds, staged approvals, regression testing and rollback.
6. **Governance and recovery:** accountable authority, incident disclosure,
   appeal, coordinated response, post-incident learning and public oversight.

These layers are complementary, not interchangeable. More models voting does
not automatically create independent oversight: shared providers, training data,
architectures, incentives or evaluation sets can produce correlated failures.

## ARK integration map

The atlas is a read-only research catalog. It does not itself block actions,
restrict tools, stop a process or revoke credentials.

- Existing ARK research surfaces include GridWorld, scripted agents,
  perturbations, evaluation/monitoring, metrics, corrigibility, limiters,
  governance and the Researcher Risk Observatory.
- The supplied maintainer inventory identifies Constitution PR #48, Lighthouse
  PR #54, resource governor PR #62 and hosted-model safety regression PR #79 as
  unmerged work. These are references for audit, not active main-branch
  guarantees.
- Guardian Mesh and early-warning work should consume atlas entries as
  evaluation-planning input, not as automatic evidence that a model is unsafe.
- External action enforcement, provider-wide live monitoring, reliable
  shutdown under adversarial control and real-world ASI containment remain
  separate engineering and research problems.

## Suggested research workflow

For each risk:

1. Read the record and its source material.
2. Write a falsifiable hypothesis and define a bounded, non-harmful test.
3. Record the exact model/version, system configuration, tools, permissions,
   environment, evaluator version and random seed.
4. Run baseline and adversarial conditions with independent scoring.
5. Report detection rate, false-positive rate, severity, recovery, uncertainty
   and failures of the evaluator itself.
6. Update coverage only after code, tests and operational boundaries are
   reviewed. Keep unknowns and unresolved disagreements visible.

## Research sources

- [International AI Safety Report 2026](https://internationalaisafetyreport.org/publication/international-ai-safety-report-2026)
  — loss of control, relevant capabilities, deployment context, access and
  permissions, and evaluation limitations.
- [UK AI Security Institute: How AI systems are becoming harder to monitor](https://www.aisi.gov.uk/blog/how-ai-systems-are-becoming-harder-to-monitor)
  — monitorability and limitations of action/reasoning monitoring.
- [AI Control: Improving Safety Despite Intentional Subversion (ICML 2024)](https://proceedings.mlr.press/v235/greenblatt24a.html)
  — protocols designed to remain safe when an untrusted model attempts
  subversion.
- [ControlArena: Introduction to Control](https://control-arena.aisi.org.uk/intro-to-control.html)
  — trusted/untrusted model protocols, monitors and deployment-level escalation.
- [METR Time Horizon Analysis](https://github.com/METR/eval-analysis-public)
  — task-duration capability measurement; a time-horizon metric is not an ASI
  score or a direct estimate of autonomous runtime.

## Non-goals

The atlas does not predict when ASI will emerge, identify a future first
superintelligent model, infer consciousness or intent, assign calibrated
catastrophe probabilities, or claim that any single mitigation guarantees
safety. It is a living research index for designing, testing and auditing
defence-in-depth.

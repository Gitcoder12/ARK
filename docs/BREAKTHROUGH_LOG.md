# ARK Breakthrough Log

Record validated improvements and research findings. This is an evidence log, not a marketing page.

## What qualifies

A breakthrough must be specific, measurable, reproducible, and bounded by its test conditions. Record negative results when they eliminate a hypothesis or expose a hidden failure mode.

## Baseline validated capabilities (from repository documentation)

### ARK-B-001 — Reproducible synthetic GridWorld research loop

- **Status:** Documented capability; re-verify against the current commit before external claims
- **Area:** Environment, agents and experiments
- **Finding:** ARK documents a deterministic GridWorld with scripted baseline agents, perturbation conditions, runtime monitoring, episode metrics and traces.
- **Why it matters:** It creates a controlled environment for repeatable alignment and reliability experiments.
- **Boundary:** This is not evidence of generalization to real-world autonomous systems or frontier models.
- **Reproduction:** Follow the current README quick-start commands and record exact commit, seeds and generated output.
- **Evidence to attach:** Test output, baseline/perturbed run artifacts and metric definitions.

### ARK-B-002 — Explicit intervention outcomes in the runtime monitor

- **Status:** Documented capability; verify exact implementation and current tests
- **Area:** Evaluation
- **Finding:** The documented runtime monitor exposes ALLOW / BLOCK / REPLAN decisions.
- **Why it matters:** The decision is inspectable and can be compared with agent outcomes.
- **Boundary:** Intervention correctness, false-positive rate and recovery performance require separate measurement.
- **Evidence to attach:** Unit tests and a trace showing each decision path.

### ARK-B-003 — Cross-organization research registry MVP

- **Status:** Implemented on feature branch / PR; not yet a deployed service or merged mainline capability
- **Area:** ARK GLOBAL
- **Finding:** The proposed MVP adds organization/team/project records, explicit membership acceptance, work packages, model/experiment manifests, resource commitments and an in-memory hash-chained audit history.
- **Why it matters:** It provides a concrete data model for federated research coordination.
- **Boundary:** Actor IDs are caller-supplied; storage is in-memory; no identity federation, remote policy enforcement, payment rail or production federation is provided.
- **Evidence to attach:** PR link, exact head SHA, focused test run and CI result.

## New breakthrough entry template

```markdown
### ARK-B-XXX — Short finding

- **Date (UTC):**
- **Status:** Implemented / Tested / Replicated
- **Research question / hypothesis:**
- **Module and commit SHA:**
- **Baseline and comparison:**
- **Protocol, dataset, model revision and seeds:**
- **Metric(s), sample count and uncertainty:**
- **Observed result:**
- **Raw artifacts and exact reproduction command:**
- **Independent replication / reviewer:**
- **Limitations and possible confounders:**
- **What changed in our understanding:**
- **Related failure, experiment, PR or paper:**
```

## Promotion rule

A result may be described as **Tested** only when the exact commit and command are recorded. Use **Replicated** only after an independent reproduction. Do not convert an implementation milestone into a scientific finding without measured evidence.

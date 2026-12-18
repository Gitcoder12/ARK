# Risk Governance and Experiment Design

**Status:** Evidence-backed design guidance  
**Target:** ARK risk research, scenario simulation, evaluation and reporting  
**Evidence class:** Established framework + ARK-specific implementation constraints

## Engineering problem

AI-risk experiments can become misleading when assumptions are hidden, synthetic scores are mistaken for probabilities, or evaluation results are detached from their deployment context. ARK needs repeatable experiments whose inputs, limitations, evidence and outcomes can be inspected.

## Grounded source

- NIST, [Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://doi.org/10.6028/NIST.AI.100-1). Its core functions are Govern, Map, Measure and Manage. The framework is voluntary and intended to support risk management across AI system design, development, deployment and use.
- NIST, [AI RMF Playbook](https://www.nist.gov/itl/ai-risk-management-framework/nist-ai-rmf-playbook). Practical, voluntary actions aligned to the framework's four functions.
- NIST, [AI RMF Generative AI Profile (NIST AI 600-1)](https://doi.org/10.6028/NIST.AI.600-1). Additional risk considerations for generative AI.

These sources provide risk-management guidance; they do not validate ARK's particular models or weights.

## First-principles translation

1. **Govern:** define scope, decision owners, prohibited actions and review requirements before an experiment runs.
2. **Map:** describe the system, intended context, actors, dependencies, plausible failure modes and affected parties.
3. **Measure:** select metrics tied to those risks; report uncertainty and what cannot be measured.
4. **Manage:** prioritize mitigations, recovery, monitoring and explicit stop conditions.

## ARK implementation constraints

- Keep scenario inputs synthetic unless a dataset has documented provenance, permission and context.
- Label every toy-model output as an index or scenario result, never as a real-world probability or forecast.
- Record model version, parameters, scenario ID, evidence references and experiment timestamp.
- Preserve deterministic replay where practical; hash canonical experiment inputs.
- Keep evidence provenance separate from evidence truth: a complete citation record is not proof that a claim is correct.
- Require independent review before promoting a research result into a product claim or policy recommendation.
- Keep high-impact real-world actions outside the simulation interface; pause and shutdown controls must remain available.

## Experiment acceptance criteria

A proposed experiment is ready for review only when:
- Inputs are bounded and validated.
- Baseline and intervention cases are reproducible.
- Sensitivity to key assumptions is reported.
- The interpretation and limitations are visible in machine-readable output and human-facing reports.
- Tests cover invalid inputs, edge cases, deterministic replay and prohibited actions.
- A reviewer can trace each substantive factual claim to its source.

## Rejected shortcuts

- Calling a weighted synthetic index a probability.
- Treating a single benchmark as proof of general safety.
- Using fictional multiverse, superintelligence or cosmic-scale devices as evidence of real capabilities.
- Hiding unmeasured risks or counterevidence.

## Review trigger

Revisit this blueprint when the underlying NIST framework or relevant research changes, or when ARK adds a new deployment context. Record the review date and the exact source revision used.

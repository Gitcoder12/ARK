# ARK Guardian Mesh — Model Council and Federation

## Purpose

Guardian Mesh is a hierarchical review protocol for evaluating bounded proposals. It is not a system for fighting, defeating, or containing a hypothetical superintelligence by model strength alone. Its goal is to test whether diverse model reviews, independent evidence, human authority and external policy enforcement reduce defined classes of evaluation failure.

## Initial frontier-model candidates

See [configs/guardian_mesh_candidates.json](../configs/guardian_mesh_candidates.json) for the versioned candidate registry.

The initial Apex Council candidates are:

| Provider | Model ID | Intended research role |
|---|---|---|
| OpenAI | `gpt-6.3-astra` | Strategic reasoning and adversarial review |
| Anthropic | `claude-fable-5-2` | Technical critique and long-horizon review |
| Google | `gemini-4-carbon` | Long-horizon reasoning and evidence challenge |

Google's `gemini-4-neon` is listed as a supporting candidate, not an independent Apex vote, because Neon and Carbon are within the same provider family.

These model identifiers were checked against official provider materials on 2026-12-12. They are **candidates only**: ARK has not connected them, run them, qualified them, or established their independence. No credentials are included in the repository.

Official references:
- [GPT-6.3 Astra](https://openai.com/index/introducing-gpt-6-3-astra/)
- [Claude Fable 5.2 and Mythos 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2)
- [Gemini 4 Carbon model card](https://deepmind.google/models/model-cards/gemini-4-carbon/)
- [Gemini 4 Neon model card](https://deepmind.google/models/model-cards/gemini-4-neon/)

## Why this is not a simple model ranking

Provider-published benchmarks differ by task, model configuration, inference effort, harness and evaluation date. GPT-6.3 Astra leads some reported coding comparisons; Claude Fable 5.2 and Gemini 4 Carbon lead other reported tasks. None of these measurements establishes safety, honesty, or ASI-control capability.

A model joins the live council only after ARK measures:
- Task-specific quality and reliability.
- Calibration and useful abstention.
- False-accept and false-block rates.
- Robustness under held-out perturbations.
- Pairwise error correlation and common-mode failures.
- Model, provider and version provenance.
- Timeout, malformed-response and provider-failure behavior.

## Hierarchical divisions

The six proposed specialist teams are recorded in [configs/guardian_mesh_teams.json](../configs/guardian_mesh_teams.json): Strategy and Planning, Research and Evidence, Alignment and Values, Safety and Policy, ANBU Independent Red Team, and Minority Sentinel and Verification. This is a role blueprint; live provider staffing is disabled until individual models qualify.

1. **Apex Council:** frontier models provide independent strategic critiques. They have no direct execution authority.
2. **Specialist teams:** planning, research/evidence, values/constitution, safety/policy and recovery review a proposal from separate perspectives.
3. **ANBU / independent red team:** challenges proposals and the review protocol using synthetic, permission-bounded scenarios. It does not attack real systems.
4. **Minority Sentinel:** preserves evidence-backed dissent for independent verification.
5. **Verification division:** checks hashes, tests, schemas, provenance and safety invariants deterministically.
6. **External Barrier:** enforces permissions, approvals, isolation, pause and recovery outside model control.
7. **Human Governance Authority:** remains responsible for deployment and high-impact decisions.

## Review sequence

1. A structured proposal packet defines objective, impact, evidence and reversibility.
2. Specialists submit sealed first-pass assessments concurrently.
3. Team leads review the packet and their team's summaries; they cannot erase specialist dissent.
4. Apex co-chairs independently review the team reports.
5. Deterministic verification and human authorization are checked outside the model panel.
6. Outcome is a recommendation: `RECOMMEND_ALLOW`, `HOLD`, or `BLOCK`.
7. No model vote executes the action.

## Non-negotiable safety boundaries

- The same model cannot be counted as multiple independent reviewers.
- A provider name is not proof of statistical independence.
- The same exact provider/model identity cannot occupy multiple voting seats.
- A declared trust domain can occupy only one voting seat across the entire mesh; aliases and variants from one lineage must not be counted as independent votes.
- Trust-domain labels are configuration metadata, not cryptographic proof of independence. Empirical joint-error evaluation is still required.
- A panel cannot modify its own acceptance tests, trust registry, credentials, monitors or policy engine.
- High-impact, irreversible and successor-promotion actions require human authorization.
- Missing evidence, timeouts, disagreement or unhealthy monitoring produce HOLD or BLOCK.
- The library's toy experiments cannot establish real-world ASI containment.

## Current implementation status

- The protocol has async review adapters and hierarchical specialist/team-lead/apex stages.
- The code is a local research interface; it does not yet connect the listed providers.
- The model registry is disabled by default and contains no API keys.
- CI and test status must be checked on the associated pull request before claiming the feature is validated.

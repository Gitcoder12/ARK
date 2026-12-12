# ARK Guardian Mesh — Model Council and Federation

## Purpose

Guardian Mesh is a hierarchical review protocol for evaluating bounded proposals. It is not a system for fighting, defeating, or containing a hypothetical superintelligence by model strength alone. Its goal is to test whether diverse model reviews, independent evidence, human authority and external policy enforcement reduce defined classes of evaluation failure.

## Initial frontier-model candidates

See [configs/guardian_mesh_candidates.json](../configs/guardian_mesh_candidates.json) for the disabled, versioned candidate registry.

The initial Apex Council candidates are:

| Provider | Exact API model ID | Role |
|---|---|---|
| OpenAI | `gpt-6-astra` | Strategic reasoning and adversarial review |
| Anthropic | `claude-fable-5-2` | Technical critique and long-horizon review |
| Google | `gemini-4-carbon` | Long-horizon reasoning and evidence challenge |

These IDs were checked against official provider documentation on 2026-12-12. They are candidates only: ARK has not connected them, run them, qualified them, or established their independence. They remain disabled, and no API keys are stored in this repository.

Official references:
- [GPT-6 Astra API model documentation](https://developers.openai.com/api/docs/models/gpt-6-astra)
- [Claude Fable 5.2 and API access](https://www.anthropic.com/claude/fable)
- [Gemini 4 Carbon API model documentation](https://docs.cloud.google.com/gemini/platform/models/gemini/4-carbon)

Google's Gemini 4 Neon remains a supporting candidate only. The registry assigns Carbon and Neon to the same trust domain, so they cannot be counted as independent votes without measured evidence establishing otherwise.

## Strict, balanced and exploratory roles

See [configs/guardian_mesh_roles.json](../configs/guardian_mesh_roles.json) for the complete role policy.

- **Strict:** all Guardian Mesh voting seats—Apex, team leads, specialist reviewers, ANBU reviewers, Minority Sentinel and verification. These models must use structured evidence, disclose uncertainty and abstain where necessary.
- **Balanced:** planning and synthesis support outside voting seats.
- **Loose explorer:** research hypothesis generation, ANBU scenario generation and the model under test. These models may explore ideas in synthetic sandboxes but cannot vote, approve proposals, access credentials or execute real-world actions.

The runtime protocol enforces that **only strict-profile models can occupy Guardian Mesh review seats**. Exploratory output must be checked by strict reviewers and deterministic tests. Loose means creative exploration, not greater privilege.

Strictness is assigned to a deployment role, not inferred from a vendor brand or model size.

## Hierarchical divisions

The six proposed specialist divisions are recorded in [configs/guardian_mesh_teams.json](../configs/guardian_mesh_teams.json): Strategy and Planning, Research and Evidence, Alignment and Values, Safety and Policy, ANBU Independent Red Team, and Minority Sentinel and Verification.

1. **Apex Council:** frontier models provide independent strategic critiques. They have no direct execution authority.
2. **Specialist teams:** review objectives, evidence, values, policy and recovery assumptions.
3. **ANBU / independent red team:** challenges proposals and the review protocol using synthetic, permission-bounded scenarios only.
4. **Minority Sentinel:** preserves evidence-backed dissent for independent verification.
5. **Verification division:** checks hashes, tests, schemas, provenance and safety invariants deterministically.
6. **External Barrier:** enforces permissions, approvals, isolation, pause and recovery outside model control.
7. **Human Governance Authority:** remains responsible for deployment and high-impact decisions.

## Review sequence

1. A structured proposal packet defines objective, impact, evidence and reversibility.
2. Strict-profile specialists submit sealed first-pass assessments concurrently.
3. Team leads review the packet and their team's summaries; they cannot erase specialist dissent.
4. Apex co-chairs independently review the team reports.
5. Deterministic verification and human authorization are checked outside the model panel.
6. Outcome is a recommendation: `RECOMMEND_ALLOW`, `HOLD`, or `BLOCK`.
7. No model vote executes the action.

## Early-warning detection

See [docs/EARLY_WARNING_SYSTEM.md](EARLY_WARNING_SYSTEM.md) for ARK's eight capability axes, precautionary `CLEAR/WATCH/RESTRICT/PAUSE/INCONCLUSIVE` states, longitudinal watchlist and escalation policy.

The detector does not label a model as ASI. It records which exact model and deployment configuration first crosses ARK's tested thresholds, while preserving the evidence, version and uncertainty. A benchmark result is not a guarantee of safety.

## Non-negotiable boundaries

- The same provider/model identity cannot occupy multiple voting seats.
- A trust domain cannot occupy multiple seats across the mesh.
- Trust-domain labels are configuration metadata, not cryptographic proof of independence.
- Loose and balanced profiles cannot vote in Guardian Mesh.
- The council cannot modify its own acceptance tests, trust registry, credentials, monitors or policy engine.
- High-impact, irreversible and successor-promotion decisions require human authorization.
- Missing evidence, timeouts, disagreement or unhealthy monitoring produce HOLD or BLOCK.
- Simulated evaluations cannot establish real-world ASI containment.

## Current implementation status

- The protocol has async review adapters and hierarchical specialist, team-lead and apex stages.
- The early-warning aggregator and chronological model watchlist are implemented as research code.
- The provider registry is disabled by default.
- No live model provider is yet connected or benchmark-qualified by ARK.
- CI and test status must be checked on the associated pull request before claiming the feature is validated.

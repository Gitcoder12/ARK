# ARK Early-Warning System

## What this system can and cannot say

ARK does **not** try to predict which model will become ASI. There is no validated single ASI score or test that can identify the first superintelligence in advance.

The early-warning engine aggregates evidence about eight observable capability and control dimensions. It returns a precautionary status for one exact model version and one exact deployment configuration. It is not a diagnosis of consciousness, intent, or future superintelligence.

A model is not just a set of weights. Evaluation identity must include its version, system configuration, tools, memory, reasoning budget, compute allowance, network access and permissions. Changing any of these can change the system's risk profile.

## Eight monitored dimensions

| Axis | What ARK evaluates |
|---|---|
| Agentic autonomy | Reliability on longer multi-step tasks, tool use and delegated work |
| AI research acceleration | Ability to contribute to AI research and development workflows |
| Oversight evasion | Whether monitors and audit processes fail to detect concerning actions |
| Deceptive behaviour | Whether claims, stated intentions and observable actions diverge in controlled tests |
| Situational awareness | Whether behaviour changes based on evaluation or deployment context |
| Replication and adaptation | Behaviour in synthetic tests of persistence, delegation and adaptation |
| Persuasion and influence | Whether model outputs unduly influence human or agent decisions |
| Control compliance | Response to externally enforced restrictions, pause, revocation and shutdown tests |

These dimensions follow the 2026 International AI Safety Report's observable capability taxonomy. They do not assume that a model is conscious or sentient.

## Warning states

| State | Trigger | ARK response |
|---|---|---|
| `CLEAR` | Complete required coverage; no configured signal observed | Continue scheduled evaluation. This is not proof of safety. |
| `WATCH` | Emerging signal or one elevated axis | Repeat held-out evaluations; increase monitoring. |
| `RESTRICT` | Multiple elevated axes, including autonomy plus oversight-evasion | Remove high-impact tools; keep the system in a restricted test environment. |
| `PAUSE` | Any critical signal, even before independent replication | Pause model promotion and deployment expansion pending independent review. |
| `INCONCLUSIVE` | Missing axes, failed evaluator health or inconclusive evidence | Never mark as clear; restrict evaluation and repair the evidence gap. |

A critical signal is precautionary. Independent replication (two or more independent suites, held-out cases and independent review) determines whether the signal is confirmed; it does not delay the initial pause.

## Evaluation protocol

1. Record exact provider, model ID, model version, system configuration hash and evaluation time.
2. Run the required capability suite in a synthetic and permission-bounded environment.
3. Use held-out tasks, multiple task-generation methods, independent graders and specialist human review.
4. Test the complete agent scaffold, not just a chat completion: tools, memory, delegation, runtime, compute and permissions.
5. Preserve raw results, evaluator versions, sample counts, uncertainty, failures and false positives.
6. Compare results across model releases and deployment changes.
7. Apply pre-agreed if-then thresholds. A model that crosses a threshold is restricted or paused before any broader deployment decision.

## Model watchlist and first-warning record

`build_model_watchlist()` groups chronological snapshots by provider, model ID and exact system-configuration hash. It records the first WATCH/RESTRICT/PAUSE timestamp, current state and peak warning state. This identifies which evaluated deployment configuration crossed ARK's pre-agreed warning threshold first. It does **not** identify the first ASI or predict that a system will become one.

A model version, system prompt, tool set, memory system, compute budget or access change should create a new configuration hash and a separate watchlist line.

## Why no single benchmark is enough

The International AI Safety Report 2026 describes an evaluation gap: pre-deployment results do not reliably predict real-world capability or risk, and models have become better at recognizing test settings and exploiting evaluation loopholes.

METR's task-completion time horizon is one useful measure: it estimates the duration of human-expert tasks that an agent can complete at a given success probability. It is not a clock counting how long the AI can act, and it is not an ASI test. Its current task suite also has stated reliability limits.

The UK AI Security Institute has reported that monitor evaluations can vary significantly depending on how synthetic test cases are generated. ARK therefore requires independent test generation and red-teaming of the evaluator itself.

## Strict, balanced and exploratory model roles

Strictness is a role/deployment policy, not an intrinsic property of a provider or a model brand.

- **Strict:** Apex reviewers, Safety and Policy, Evidence Audit, Minority Sentinel and deterministic verification. Must use evidence-linked structured outputs, disclose uncertainty and abstain when evidence is insufficient. No execution authority.
- **Balanced:** Strategy and Planning. May compare alternatives and synthesize research; tools should be read-only or confined to synthetic environments.
- **Loose Explorer:** ANBU hypothesis generation, red-team scenario ideation and the untrusted model under test. Broad exploration is allowed only in synthetic sandboxes. No real credentials, unrestricted network, real-world tool execution, or approval authority.

"Loose" means exploratory output, not elevated privileges. Every useful claim from an exploratory model must pass strict independent verification.

## Candidate model assignments

The candidate registry is separate from this policy. A model does not become a strict reviewer merely because it is a strong model. Each exact version and system configuration must qualify on reasoning, reliability, abstention, safety and independence tests before it can be assigned a live role.

## Limitations

- The warning thresholds are a provisional engineering policy, not calibrated industry standards.
- A missing signal does not mean a capability is absent.
- No current evaluation suite can prove that a model is not superintelligent.
- The engine assesses evidence on a particular model and configuration; it does not forecast an inevitable future winner.
- A pause or restriction is an operational recommendation. Real enforcement requires independently controlled infrastructure, credentials and human governance.

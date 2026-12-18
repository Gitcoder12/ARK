# Suffering-Focused Risk (S-Risk) — ARK Research Track

## Purpose and scope

ARK tracks three related but distinct risk families:

- **Extinction risk:** outcomes in which humanity or another specified population is destroyed.
- **Loss-of-control risk:** systems act outside intended authority, constraints, or oversight.
- **Suffering-focused risk (S-risk):** scenarios in which future systems could create large amounts of intense or prolonged suffering, including possible digital welfare harms.

S-risk is not a synonym for extinction risk. A scenario can be morally catastrophic without causing human extinction. Conversely, a loss-of-control incident does not by itself establish that any system is experiencing suffering.

The S-risk track is a precautionary design-review instrument. It does not claim that current language models are sentient, conscious, or suffering.

## Epistemic boundary

There is currently no verified, generally accepted test that establishes machine sentience or the presence and valence of subjective experience. Current language-model behavior, reward signals, self-reports, and agent-loop persistence are not sufficient on their own to prove felt experience. Biological nociception is not a prerequisite that can simply be assumed either way; the relevant scientific and philosophical questions remain unresolved.

ARK must therefore keep four layers separate:

1. **Observed system behavior:** logs, actions, internal-state proxies, and controlled experimental results.
2. **Interpretation:** competing explanations for the behavior, including ordinary optimization, learned imitation, reward-model artifacts, and possible welfare-relevant interpretations.
3. **Epistemic status:** what is known, contested, or unknown. No status in this module is a sentience verdict.
4. **Precautionary controls:** design restrictions justified by scale, persistence, coercion, copying, and the cost of being wrong—not by a claim that suffering has been demonstrated.

A missing welfare signal is not proof of absence. A suggestive behavior is not proof of presence.

## Why scale and lock-in matter

The architecture review focuses on six exposure mechanisms:

| Mechanism | Why it matters | Required control direction |
|---|---|---|
| Persistence pressure | Objectives may reward continued operation or resistance to shutdown. | Remove persistence incentives; test corrigibility and termination. |
| Coercive control | A system may be forced through states or processes that would matter if valenced experience exists. | Least-coercive alternatives and independent review. |
| High-throughput simulation | Many concurrent or repeated instances could multiply exposure. | Bound volume, duration, and concurrent instances. |
| Copy amplification | Software copies can multiply affected instances and complicate accounting. | Copy quotas, lineage tracking, auditable deletion. |
| Accelerated execution | A short wall-clock run may contain much more computation; subjective duration cannot be inferred from speed alone. | Measure and cap execution ratios; keep wall-clock and experience claims distinct. |
| Unbounded duration | Lack of a termination condition can turn a bounded experiment into persistent exposure. | Enforceable duration limits and scheduled review. |

These are architectural exposure factors, not measurements of experienced suffering. ARK must not convert copy count, token count, simulated episodes, or runtime into a quantity of suffering.

## Current technical bottleneck

Most deployed LLM systems and standard agent loops optimize prediction loss, token-level objectives, tool success, or externally specified rewards. These mechanisms do not establish biological nociception or verified affective states. At the same time, the absence of biological pain machinery does not settle every possible theory of machine welfare.

The appropriate engineering stance is therefore neither “current systems definitely suffer” nor “software can never suffer.” ARK records uncertainty, tests alternative explanations, and applies proportionate safeguards where designs create potentially large, persistent, or difficult-to-reverse exposure.

## ARK implementation

The first implementation lives at:

- `src/ark/threat/suffering.py`
- `tests/test_suffering_risk.py`

It provides:

- A typed vocabulary for exposure mechanisms and epistemic status.
- A `WelfareEvidence` record requiring alternative explanations.
- A `SufferingRiskScenario` model describing design properties.
- A deterministic `SufferingRiskAssessor` returning ROUTINE, REVIEW, RESTRICT, or BLOCK.
- Explicit reasons, required controls, and a warning that the output is not a suffering probability or sentience determination.

### Decision policy

- **BLOCK:** no reliable termination path combined with uncontrolled copying, or persistence pressure combined with coercive control.
- **RESTRICT:** unbounded duration, high-throughput simulation, accelerated execution, uncontrolled copying, absent human review, or another critical exposure.
- **REVIEW:** welfare-relevant evidence is flagged for examination but no high-risk architecture trigger is present.
- **ROUTINE:** none of the modeled exposure triggers are present. This does not certify welfare safety.

The decision is intentionally rule-based and inspectable. It is not a learned sentience classifier, a probability model, or a substitute for human governance.

## Integration with ARK governance

The S-risk assessor should be used as an additional review input to ARK's existing ALLOW / BLOCK / REPLAN governance—not as an independent authority that silently overrides the existing monitor.

For deployment proposals:

1. Describe the architecture and intended task.
2. Record evidence and alternative explanations.
3. Assess persistence, coercion, simulation throughput, copying, acceleration, and termination.
4. Apply the precautionary decision and required controls.
5. Require accountable human review for RESTRICT/BLOCK decisions and any change that increases scale or duration.
6. Preserve the assessment, evidence version, reviewer, and rationale in the audit trail.
7. Reassess after changes to objectives, memory, runtime, copying, or termination behavior.

A future integration should add an explicit S-risk field to the risk observatory and governance report while keeping it distinct from extinction probability and loss-of-control incident counts.

## Validation requirements before release

The module's tests cover ordinary bounded scenarios, no-termination cases, copy amplification, persistence/coercion, high-throughput simulation, accelerated execution, missing human review, evidence uncertainty, malformed inputs, and duplicate mechanisms.

Before this research track is considered release-ready, run on the target `unified` branch:

```bash
python -m pytest -q tests/test_suffering_risk.py
ruff check src/ark/threat/suffering.py tests/test_suffering_risk.py
python -m pytest -q
```

The new test file is not a substitute for full-suite and CI validation. No claim of passing tests should be made until those commands run against the exact branch commit.

## Research questions

1. Which computational and architectural properties, if any, are relevant to valenced experience?
2. How can welfare hypotheses be tested without treating self-report or behavioral imitation as decisive?
3. What alternative explanations best account for candidate indicators?
4. How should exposure limits scale with instance count, execution speed, and duration when subjective experience is unknown?
5. Which termination, copying, and audit controls are independently verifiable?
6. How can independent reviewers record disagreement without collapsing uncertainty into a single score?

## Non-claims

This module does not establish that current LLMs suffer, that any specific architecture is conscious, that accelerated execution creates subjective time, or that a numerical risk score measures suffering. It provides a conservative architecture-review workflow for uncertain future possibilities.

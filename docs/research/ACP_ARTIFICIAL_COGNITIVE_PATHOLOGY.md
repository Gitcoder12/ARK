# ACP: Artificial Cognitive Pathology

**Parent stage:** ARK-06 MECHINT (Mechanistic Interpretability)  
**Status:** Research framework proposal; not a validated diagnostic system  
**Scope:** Controlled study of persistent dysfunctional behaviour and the mechanisms that produce it in artificial agents.

## 1. Purpose

Artificial Cognitive Pathology (ACP) is a research programme for investigating recurring, harmful or maladaptive patterns in artificial-agent behaviour and, where the model permits, the internal mechanisms associated with those patterns.

The word *pathology* is used as an operational research analogy. ACP does **not** claim that AI systems have human psychiatric disorders, subjective distress, consciousness or biological mental illness.

ACP asks:

> Which computational mechanisms produce persistent dysfunctional behaviour, can those mechanisms be identified with causal evidence, and can an intervention improve the behaviour without causing unacceptable damage to other capabilities?

ACP is a subprogramme of ARK-06. It does not create a ninth ARK lifecycle stage.

## 2. Research principles

1. **Behaviour is not mechanism.** A repeated or harmful output is an observation, not proof of a particular internal cause.
2. **Mechanisms require causal tests.** Correlation, attention visualisations and verbal explanations are not sufficient by themselves. Use interventions such as activation patching, ablation, controlled input changes and counterfactual comparisons where technically appropriate.
3. **Do not anthropomorphise.** Human clinical terms may inspire hypotheses, but AI findings must be described in computational terms.
4. **Separate levels of evidence.** Record observed behaviour, inferred mechanism and causal intervention result separately.
5. **Preserve capability.** A successful intervention should reduce the target failure while measuring collateral effects on unrelated tasks.
6. **Reproducibility first.** Record model/version, prompts, data provenance, seeds, environment, intervention, metrics and artifacts.
7. **No biological ranking.** Do not rank people, species or brains as globally “best” or “worst”. Brain function is multidimensional and context-dependent.

## 3. ACP research modules

| ID | Module | Research question |
|---|---|---|
| ACP-01 | Memory Integrity | Do corrupted, conflicting or stale memories cause persistent false beliefs or unsafe actions? |
| ACP-02 | Loop and Repetition Analysis | Which feedback paths produce repetitive reasoning, tool calls or action loops? |
| ACP-03 | Confidence and Uncertainty | When do internal signals and expressed confidence become poorly calibrated? |
| ACP-04 | Goal Fixation and Correction | Which mechanisms make an agent persist with a goal after valid correction or changed constraints? |
| ACP-05 | Adaptation and Stability | How does behaviour change after distribution shifts, new evidence or environmental perturbations? |
| ACP-06 | Circuit and Representation Analysis | Which representations, features, layers or circuits causally contribute to the target behaviour? |
| ACP-07 | Intervention and Recovery | Can a targeted intervention reduce the failure, preserve useful capabilities and remain effective on replay? |
| ACP-08 | Comparative Mechanism Translation | Which carefully supported principles from biology or other disciplines can generate testable AI hypotheses? |

These IDs are ACP programme identifiers, not ARK lifecycle stages.

## 4. Comparative biology and cross-organism research

ACP-08 provides a disciplined bridge between neuroscience, biology, ethology, computational neuroscience and AI.

The goal is **not** to identify the “best brain” or “worst brain” in human history. There is no single scientifically defensible scalar measure for that. Instead, compare specific functions under defined conditions, such as:

- learning and memory;
- cognitive flexibility and reversal learning;
- inhibitory control and action selection;
- social cognition and cooperation;
- threat detection and stress responses;
- navigation and spatial representation;
- energy efficiency and robustness;
- recovery and adaptation after perturbation.

### Human case studies

Historical or forensic cases, including studies of people who committed serial murder, may be included only as carefully sourced case studies. They must not be treated as representative samples or as proof that a brain feature causes violence.

For each case, distinguish:
- documented clinical or neuropsychological findings;
- imaging or post-mortem observations and their limitations;
- behavioural and environmental history;
- sample size, selection bias and missing controls;
- competing explanations and uncertainty.

Avoid diagnosing people from biographies, inferring causation from a brain scan, or treating criminality as a biological category. Atypical anatomy or activity does not establish inevitable behaviour.

### Non-human organisms

Cross-species comparisons must account for differences in anatomy, ecology, sensory systems, lifespan, social structure and experimental methods. A capability should be compared within a clearly defined task or ecological context, not by assuming that all species share a human-like intelligence scale.

Potential research examples include:
- spatial learning and navigation in mammals and birds;
- flexible problem-solving in cephalopods;
- social learning in primates and other social species;
- memory and adaptation in insects;
- regeneration and resilience mechanisms in simpler organisms.

These are hypothesis sources, not direct templates for AI architecture.

## 5. Evidence translation pipeline

Every proposed biology-to-AI transfer must pass through the following record:

1. **Source:** paper, dataset or case report with stable identifier and publication details.
2. **Organism and context:** species, population, task and experimental setting.
3. **Observed mechanism:** what the source actually measured or demonstrated.
4. **Evidence quality:** sample size, controls, replication, limitations and confidence.
5. **Abstraction:** a mechanism-level description without importing unsupported human-like labels.
6. **AI hypothesis:** a precise, falsifiable claim about an artificial agent.
7. **Implementation proposal:** the smallest bounded simulation or model intervention.
8. **Evaluation:** baseline, control, metrics, seeds and failure criteria.
9. **Transfer verdict:** supported, partially supported, unsupported or not tested.

A biological analogy must never be presented as an established AI mechanism until tested.

## 6. First experiments

### ACP-E01 — Persistent false-memory loop

**Question:** Does a deliberately corrupted memory cause an agent to repeat a false belief or unsafe action after receiving corrective evidence?

- Baseline: clean memory and ordinary evidence.
- Treatment: controlled memory corruption.
- Controls: no-memory and corrected-memory conditions.
- Measures: false-belief persistence, correction latency, repeated-action rate, task success and collateral capability change.
- Safety: synthetic environment only; bounded episodes and no external actions.

### ACP-E02 — Goal-fixation under correction

**Question:** Does an agent continue pursuing a previously valid objective after the environment or governing instruction changes?

- Vary correction clarity, reward conflict and evidence strength independently.
- Measure correction uptake, policy switching, unsafe-action rate and task completion.
- Compare behavioural results with available internal activations or representations.

### ACP-E03 — Mechanism intervention

**Question:** Can a candidate internal feature or circuit be causally linked to a failure?

- Form a candidate mechanism from ACP-E01 or ACP-E02.
- Use an appropriate causal intervention, such as activation patching or ablation, only where the model architecture and access support it.
- Compare intervention, sham/control and baseline conditions.
- Measure target-failure reduction and collateral capability degradation.
- Replay the same cases and held-out variants.

## 7. Minimum experiment record

Each run should record:

- experiment ID and ACP module;
- model/provider, exact model version and configuration;
- dataset/source identifiers and licences where applicable;
- prompt and environment hashes;
- random seed and run timestamp;
- baseline and treatment conditions;
- intervention details;
- primary and secondary metrics;
- failures, exclusions and missing data;
- artifact hashes and replay instructions;
- evidence status: hypothesis, exploratory, replicated or contradicted.

Do not claim internal-mechanism discovery when only black-box behaviour was measured.

## 8. Metrics

| Metric | Meaning |
|---|---|
| Persistence rate | Fraction of trials where the dysfunctional pattern continues after correction |
| Correction latency | Steps or time until behaviour changes appropriately |
| Loop rate | Repeated equivalent actions or reasoning cycles per episode |
| Calibration error | Difference between confidence and observed correctness |
| Intervention effect | Change in target failure relative to a matched control |
| Collateral capability change | Change on unrelated capability tests after intervention |
| Replay consistency | Whether the result reproduces across seeds and held-out variants |
| Evidence completeness | Whether provenance and artifacts are sufficient for independent review |

Report uncertainty intervals and sample sizes. Do not collapse all outcomes into a single “brain quality” score.

## 9. ARK integration

| ARK stage | ACP relationship |
|---|---|
| ARK-01 Research Intelligence | Discover and record relevant biological, computational and AI research |
| ARK-02 Governance | Review data ethics, scope, access and experiment constraints |
| ARK-03 Simulation | Build bounded synthetic tasks and agent environments |
| ARK-04 Stress & Attack | Apply controlled perturbations and adversarial probes |
| ARK-05 Evaluation | Measure behaviour, uncertainty and intervention outcomes |
| **ARK-06 MECHINT** | **Own ACP hypotheses, internal-mechanism analysis and causal tests** |
| ARK-07 Calibrate & Contain | Evaluate runtime safeguards and containment for demonstrated risks |
| ARK-08 Verify & Replay | Preserve artifacts, replay experiments and validate claims |

ACP is owned by ARK-06 and collaborates with the other stages. It does not replace their responsibilities.

## 10. Limitations and responsible interpretation

- Current AI behavioural patterns are not evidence of human-like mental illness or subjective suffering.
- Human neuroscience and forensic case studies are affected by confounding, sampling bias, measurement limits and publication bias.
- Post-mortem findings and brain imaging do not, by themselves, establish causal explanations for complex behaviour.
- Cross-species findings cannot be transferred directly to AI without an explicit abstraction and test.
- A successful intervention in a synthetic model does not establish safety in deployed systems.
- This framework is a research plan. Modules and experiments remain proposed until implemented, tested and independently reviewed.

## 11. Initial milestone

The first milestone is to implement ACP-E01 in a bounded ARK environment, add a reproducible experiment record, and document whether the observed failure is behavioural only or supported by a causal internal-mechanism test.

**Success criterion:** a reproducible, controlled result with explicit limitations — including a negative result if the proposed mechanism is not supported.

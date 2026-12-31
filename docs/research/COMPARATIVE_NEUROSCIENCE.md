# Comparative Neuroscience and Connectome Research

**Parent stage:** ARK-06 MECHINT  
**Programme:** ACP-08 Comparative Mechanism Translation  
**Status:** Research programme plus an initial lightweight software toolkit

## 1. Mission

Study nervous systems across organisms, from compact invertebrate circuits to vertebrate brains. Also study plants, fungi and other organisms without animal-style nervous systems as distinct examples of distributed biological signalling.

The goal is not a universal ranking of the "best" or "worst" brain. Compare measurable functions in their ecological and experimental context:

- sensory processing and integration;
- learning, memory and behavioural flexibility;
- navigation and spatial representation;
- action selection and motor coordination;
- social communication and collective behaviour;
- energy use, robustness and recovery;
- circuit structure, dynamics and causal influence.

## 2. Research tracks

| Track | Example systems | Initial questions |
|---|---|---|
| Vertebrate neuroscience | Human, mouse, zebrafish, birds, mammals | How do specialised circuits support learning, memory and flexible behaviour? |
| Insect neuroscience | Adult/larval fruit fly, honeybee, ant | How do compact circuits support vision, navigation, learning and collective behaviour? |
| Other invertebrates | C. elegans, octopus, jellyfish, Hydra | How do small, distributed or decentralised neural systems coordinate behaviour? |
| Non-neural biology | Plants, fungi, sponges | How do electrical, chemical and distributed signals coordinate adaptation without neurons or brains? |
| Artificial systems | Small neural networks, transformers, agents | Which computational abstractions can be tested without assuming biological equivalence? |

The code catalogue contains starter organism profiles and entry-point resources. A resource link is a discovery starting point, not a claim that a complete connectome exists.

## 3. Why start with the fruit fly?

The FlyWire consortium published an adult female Drosophila melanogaster connectome with 139,255 proofread neurons and 54.5 million chemical synapses. A companion study built a leaky integrate-and-fire model using connectivity and predicted neurotransmitter identity, then tested predictions about feeding and grooming circuits.

This makes the adult fly a strong first end-to-end case: there is a whole-brain wiring resource, annotations, published computational modelling and experimentally tested circuit predictions.

Starting references:

1. Dorkenwald et al. (2024), "Neuronal wiring diagram of an adult brain", Nature. DOI: 10.1038/s41586-024-07558-y. https://www.nature.com/articles/s41586-024-07558-y
2. Shiu et al. (2024), "A Drosophila computational brain model reveals sensorimotor processing", Nature. DOI: 10.1038/s41586-024-07763-9. https://www.nature.com/articles/s41586-024-07763-9
3. FlyWire Connectome Data Explorer: https://codex.flywire.ai/

Important limits: a connectome is a structural wiring map, not a complete model of a living brain. The published model is simplified; it does not reproduce every biological process, state, behaviour or subjective experience. The dataset represents a particular specimen and sex, not every fly.

## 4. Toolkit implemented in ARK

The ark.research.comparative_brains package provides:

- a context-aware organism catalogue;
- a CSV edge-list loader (pre, post, optional weight);
- basic directed-connectome statistics;
- a deterministic, discrete-time leaky integrate-and-fire (LIF) toy simulator;
- validation for malformed endpoints, non-finite values, invalid thresholds and bounded simulation length.

Example:

    from ark.research.comparative_brains import Connectome, analyze_connectome, simulate_lif

    graph = Connectome.from_edges([
        ("sensory", "interneuron", 1.0),
        ("interneuron", "motor", 0.8),
    ])
    print(analyze_connectome(graph))
    result = simulate_lif(graph, steps=10, external_current={"sensory": 1.0})
    print(result.total_spikes)

CSV format:

    pre,post,weight
    sensory,interneuron,1.0
    interneuron,motor,0.8

Positive weights are treated as excitatory and negative weights as inhibitory in this toy model. Real datasets may encode sign, transmitter, confidence, synapse count and cell type differently. Map source data explicitly before simulation; never silently assume incompatible conventions.

### Simulator limitations

This is a small transparent baseline for testing graph ingestion and simple dynamics. It does not yet model conductance-based synapses, delays, dendrites, cell morphology, plasticity, neuromodulation, stochasticity, glia, development or closed-loop behaviour. It must not be described as a FlyWire simulation or a biologically validated model.

## 5. First research sequence

1. Dataset audit: select one organism and dataset snapshot; record licence, specimen, sex, age/stage, coverage, version and missing data.
2. Graph audit: inspect node/edge counts, directionality, duplicate edges, disconnected components, cell classes and weight semantics.
3. Reproduction: reproduce a published analysis or circuit result before proposing a new one.
4. Toy model: use the ARK LIF engine only as a controlled baseline; document every abstraction.
5. Validation: compare model output with published neural activity or behavioural observations, where compatible data exist.
6. Intervention: perturb a defined circuit and predict a measurable change; separate in-silico predictions from experimental evidence.
7. Cross-organism comparison: compare matched tasks and functions, not raw neuron counts or a single intelligence score.
8. AI translation: extract a mechanism-level hypothesis, implement the smallest artificial analogue and test against matched baselines.

## 6. Initial milestones

| ID | Milestone | Deliverable | Completion condition |
|---|---|---|---|
| CN-01 | FlyWire data audit | Versioned dataset manifest | Provenance and schema documented |
| CN-02 | Connectome ingestion | Validated edge-list adapter | Small public sample loads reproducibly |
| CN-03 | Circuit reproduction | Reproduced published circuit-level result | Output agrees within declared tolerance |
| CN-04 | LIF baseline evaluation | Simulator report | Known toy cases pass; limitations explicit |
| CN-05 | Worm comparison | C. elegans dataset audit | Stage/sex and dataset differences recorded |
| CN-06 | Insect comparison | Fly vs bee/ant task matrix | Matched task and evidence quality defined |
| CN-07 | Distributed systems comparison | Octopus / Hydra / plant / fungal mechanism notes | Neural and non-neural systems kept distinct |
| CN-08 | AI translation | Falsifiable ARK experiment proposal | Baseline, controls, metrics and stop criteria specified |

## 7. Evidence rules

Every claim must be labelled as one of:

- Source fact: directly reported by a paper or dataset.
- Reproduced: independently rerun using a documented version.
- Model output: produced by the ARK simulator or another computational model.
- Hypothesis: a proposed explanation not yet tested.
- AI translation: an explicit computational abstraction with a separate evaluation.

Do not infer consciousness, intelligence superiority, personality or dangerousness from connectome size, graph centrality or a brain scan. Do not infer causation from correlation. Do not use forensic or clinical data to classify people as inherently violent.

## 8. Next engineering step

Build a source-specific FlyWire adapter only after selecting and inspecting the exact public data product and its schema. The generic CSV interface is intentionally conservative; it must not pretend that every connectome export has the same columns or biological meaning.

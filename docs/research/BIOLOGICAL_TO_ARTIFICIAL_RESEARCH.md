# ARK-09 — Biological-to-Artificial Research (BAR)

**Status:** Research programme and literature map. This programme studies biological and artificial information-processing systems comparatively. It does not assume that biological neurons, dendrites or synapses are identical to artificial units, weights or activations.

## Mission

Understand how biological nervous systems represent information, integrate signals, learn, remember and adapt; then test whether selected computational principles can explain, inspire or improve artificial neural networks.

**Core question:** Which principles of biological information processing transfer usefully to artificial systems, which do not, and what experiments distinguish the two?

## ARK-09 structure

| Serial | Research area | Questions |
|---|---|---|
| ARK-09.1 | Neurons, dendrites and spines | How do cells integrate signals across branches and compartments? |
| ARK-09.2 | Synapses and plasticity | How do connection strengths and structures change with activity? |
| ARK-09.3 | Memory and hippocampus | How do systems balance rapid episodic learning with slower generalisation? |
| ARK-09.4 | Neural circuits and ensembles | How does information emerge from populations and connected circuits? |
| ARK-09.5 | Artificial networks | What are the corresponding mechanisms in ANNs, deep networks and transformers? |
| ARK-09.6 | Cross-domain comparison | Which computational principles are shared, approximate or fundamentally different? |
| ARK-09.7 | Experimental validation | Can a biological hypothesis produce a measurable improvement or explanation in an artificial system? |

## Foundational papers — recommended reading order

### 1. Neuroscience-Inspired Artificial Intelligence
- **Authors:** Demis Hassabis, Dharshan Kumaran, Christopher Summerfield and Matthew Botvinick.
- **Venue:** Neuron, 2017, 95(2), 245–258.
- **DOI:** [10.1016/j.neuron.2017.06.011](https://doi.org/10.1016/j.neuron.2017.06.011).
- **Why read it:** The central bridge paper. Reviews how neuroscience and AI have influenced each other and identifies shared themes in learning, memory, planning and cognition.
- **ARK use:** Start here to build the biological-to-artificial research map.

### 2. What Learning Systems Do Intelligent Agents Need? Complementary Learning Systems Theory Updated
- **Authors:** Dharshan Kumaran, Demis Hassabis and James L. McClelland.
- **Venue:** Trends in Cognitive Sciences, 2016, 20(7), 512–534.
- **DOI:** [10.1016/j.tics.2016.05.004](https://doi.org/10.1016/j.tics.2016.05.004).
- **Why read it:** Explains complementary learning systems: a hippocampal system for rapid learning of individual experiences and a neocortical system for gradual integration of structured knowledge.
- **ARK use:** Form hypotheses about memory replay, continual learning, catastrophic forgetting and fast/slow learning systems in AI.

### 3. Spine Dynamics in the Brain, Mental Disorders and Artificial Neural Networks
- **Authors:** Haruo Kasai, Noam E. Ziv, Hitoshi Okazaki, Sho Yagishita and colleagues.
- **Venue:** Nature Reviews Neuroscience, 2021, 22, 407–422.
- **DOI:** [10.1038/s41583-021-00467-3](https://doi.org/10.1038/s41583-021-00467-3).
- **Why read it:** Reviews dendritic spine dynamics and discusses their relationship to learning, memory and artificial neural networks.
- **ARK use:** Investigate whether structural and dynamic properties of biological synapses suggest useful alternatives to fixed-weight or globally updated artificial connections.

### 4. Dendritic Computing: Branching Deeper into Machine Learning
- **Authors:** Jyotibdha Acharya, Arindam Basu, Robert Legenstein, Thomas Limbacher, Panayiota Poirazi and Xundong Wu.
- **Venue:** Neuroscience, 2022, 489, 275–289.
- **DOI:** [10.1016/j.neuroscience.2021.10.001](https://doi.org/10.1016/j.neuroscience.2021.10.001).
- **Why read it:** Reviews nonlinear computation in dendrites and its possible applications to machine learning and deep learning.
- **ARK use:** A direct starting point for asking whether dendritic-style compartmental computation can improve artificial neuron models.

### 5. Synaptic Plasticity: Forms and Functions
- **Authors:** Jeffrey C. Magee and Christine Grienberger.
- **Venue:** Annual Review of Neuroscience, 2020, 43, 95–117.
- **DOI:** [10.1146/annurev-neuro-090919-022842](https://doi.org/10.1146/annurev-neuro-090919-022842).
- **Why read it:** Reviews major forms of activity-dependent changes in synaptic strength and their functional capabilities and limitations.
- **ARK use:** Compare local biological learning rules with backpropagation, optimiser updates and online/continual learning.

### 6. Recent Advances at the Interface of Neuroscience and Artificial Neural Networks
- **Publication:** 2022 review; indexed in PubMed.
- **PubMed:** [PMID 36351830](https://pubmed.ncbi.nlm.nih.gov/36351830/).
- **Why read it:** Surveys interactions between experimental/computational neuroscience and ANN research, including mechanisms that have informed architectures and training algorithms.
- **ARK use:** Use as a broad map of cellular, systems and cognitive neuroscience connections to AI; follow its references to primary studies.

### 7. Concept Transfer of Synaptic Diversity from Biological to Artificial Neural Networks
- **Venue:** Nature Communications, 2025, 16, article 5112.
- **DOI:** [10.1038/s41467-025-60078-9](https://doi.org/10.1038/s41467-025-60078-9).
- **Why read it:** A recent direct investigation of transferring the concept of synaptic diversity from biological to artificial neural networks.
- **ARK use:** High-priority paper for examining how biologically inspired diversity in connections might change artificial network learning. Read the methods and limitations before proposing a reproduction.

## Additional biological foundations

- **Dendritic Spine Dynamics in Associative Memory: A Comprehensive Review** — [PubMed PMID 37000506](https://pubmed.ncbi.nlm.nih.gov/37000506/). Review of spine dynamics across memory acquisition, consolidation and reconsolidation; notes that causal measurement remains challenging.
- **Dendritic Excitability and Synaptic Plasticity** — [Physiological Reviews](https://doi.org/10.1152/physrev.00016.2007). Explains how dendritic location and excitability shape synaptic integration and plasticity.
- **Experience-Dependent Structural Synaptic Plasticity in the Mammalian Brain** — [Nature Reviews Neuroscience](https://doi.org/10.1038/nrn2699). Reviews experience-related formation, stabilisation and elimination of synaptic structures.
- **Synaptic Ensemble Underlying the Selection and Consolidation of Neuronal Circuits during Learning** — [open-access review](https://pmc.ncbi.nlm.nih.gov/articles/PMC5332426/). Discusses ensembles and experimental approaches to testing synaptic contributions to memory.

## Research questions for ARK

1. **Dendritic computation:** Which nonlinear computations performed by biological dendrites are absent from standard artificial neuron models?
2. **Synaptic diversity:** Does heterogeneous connection behaviour improve continual learning, robustness or adaptation in a controlled ANN benchmark?
3. **Plasticity:** Can local, activity-dependent update rules reduce catastrophic forgetting compared with selected conventional baselines?
4. **Memory systems:** Can a fast episodic store plus slower integration system improve agent learning without destabilising prior capabilities?
5. **Circuit dynamics:** What can population-level representations teach us about feature interactions and circuits in artificial networks?
6. **Mechanistic comparison:** When a biological-inspired model performs better, can we identify the causal computational mechanism rather than merely report a score gain?

These are candidate questions, not novelty claims. Search prior work and reproduce relevant baselines before describing any as open problems.

## First practical experiment

**Experiment BAR-001 — Synaptic diversity and continual learning**

- Establish a small, reproducible continual-learning benchmark with sequential tasks.
- Compare a conventional fixed-architecture ANN baseline against one biologically inspired variant with heterogeneous/local connection updates.
- Keep parameter count, training data, compute budget and evaluation protocol as comparable as possible.
- Measure task accuracy, forgetting, adaptation speed, stability and compute cost.
- Use multiple seeds and report uncertainty, not only the best run.
- Inspect internal activity and weight changes to test the proposed mechanism.
- Do not claim biological equivalence: this tests a computational analogy.



## BAR-10 — Nature-to-AI Translation and Solution Discovery

BAR should not stop at describing biological systems or simulating neurons. Its primary engineering purpose is to discover useful computational principles in nature, translate them into artificial mechanisms, and test whether those mechanisms solve real weaknesses in AI systems.

**Translation loop:**

1. **Observe nature:** identify a biological capability or problem-solving mechanism (for example, dendritic integration, synaptic plasticity, replay, sparse coding or homeostasis).
2. **Explain the mechanism:** record what is experimentally observed, under what conditions, and what remains uncertain.
3. **Abstract the principle:** express the proposed computation in a technology-independent form. Do not copy biological details that are irrelevant to the function.
4. **Generate artificial candidates:** propose one or more implementations for neural networks, transformers, agents, memory systems or robotics.
5. **Predict the benefit and cost:** specify which weakness might improve, what trade-offs may appear, and what result would falsify the hypothesis.
6. **Simulate and test:** compare against strong conventional baselines under matched data, parameters, compute and evaluation conditions.
7. **Inspect and validate:** analyse internal mechanisms, run ablations and multiple seeds, and attempt independent reproduction.
8. **Promote or reject:** add a candidate to ARK only when evidence supports it. Preserve negative and inconclusive results.

### BAR solution cards

Every candidate solution should be stored as a structured, traceable record:

| Field | Required content |
|---|---|
| Biological observation | What was observed in nature, with primary source |
| Functional principle | What computation or capability may explain it |
| AI limitation | The specific artificial-system weakness being targeted |
| Proposed translation | The smallest artificial mechanism that could help |
| Prediction | A measurable expected outcome |
| Experiment | Dataset, baseline, controls and metrics |
| Risks and costs | Compute, latency, complexity, instability and safety |
| Evidence status | Idea, literature-supported, simulated, reproduced or validated |
| Decision | Promote, revise, defer or reject |

The system should surface several candidate solutions when evidence supports different interpretations. It must not present generated ideas as discoveries or established scientific facts.

### Initial solution tracks

- **BAR-S01 — Dendritic computation to richer artificial units:** test whether compartmental, nonlinear integration improves representation or parameter efficiency.
- **BAR-S02 — Synaptic diversity to adaptable connections:** test heterogeneous connection behaviour for continual learning and robustness.
- **BAR-S03 — Metaplasticity to controlled learning:** test whether learning-rate or plasticity regulation reduces forgetting while preserving the ability to learn.
- **BAR-S04 — Complementary learning systems to hybrid memory:** combine rapid episodic storage/replay with slower consolidation in artificial agents.
- **BAR-S05 — Homeostasis to stable AI:** test mechanisms that keep activity and learning within useful ranges as systems adapt.
- **BAR-S06 — Neural population coding to robust representations:** test whether population-level representations improve noisy-input handling and generalisation.
- **BAR-S07 — Biological–digital interfaces:** investigate how living neural cultures could exchange signals with digital systems through validated recording and stimulation interfaces. This is a laboratory research track, not a home-build instruction.

### What BAR is allowed to improve

BAR-generated mechanisms may be tested as modules for:
- artificial neural networks and continual-learning systems;
- transformer memory, routing and adaptive computation;
- agent planning, feedback and error correction;
- robotics and sensorimotor control;
- model interpretability, reliability and robustness.

A candidate must solve a defined problem, not be added merely because it resembles biology.

## BAR simulation and prototype roadmap

**Phase A — Computational biology sandbox**
- Implement or adapt spiking-neuron, synapse, dendrite and plasticity simulations.
- Provide controllable stimuli, recorded activity, visualisation and reproducible seeds.
- Reproduce a published small-scale result before making new claims.

**Phase B — Nature-to-AI translation bench**
- Turn a biological mechanism into a minimal artificial module.
- Plug it into a conventional model or agent through a clean interface.
- Run matched comparisons, ablations and failure analysis.
- Keep the biological simulator separate from the artificial implementation so that transfer claims remain testable.

**Phase C — ARK integration**
- Connect validated modules to ARK experiments through versioned adapters.
- Use ARK evaluation and verification stages to measure reliability, safety and repeatability.
- Never allow an experimental biological-inspired module to bypass ARK safety controls.

**Phase D — Living-neuron collaboration**
- Only after the software pipeline is mature, collaborate with a qualified laboratory to evaluate real neuronal cultures and multi-electrode-array interfaces.
- Require appropriate institutional ethics, biosafety, trained personnel, validated hardware and documented protocols.
- Treat living-neuron results as a separate evidence class from simulations.

## BAR success criteria

BAR succeeds when it produces a reproducible, evidence-backed artificial mechanism that improves a defined capability or explains a failure mode—not when it merely creates a biologically realistic simulation.

For every claimed improvement, report:
- baseline and comparison model;
- task and dataset;
- parameter and compute budgets;
- repeated-run statistics;
- ablations and failure cases;
- code, configuration and data provenance;
- whether the result was simulated, reproduced or independently validated.

## Evidence rules

- Separate biological observations, computational abstractions, ANN implementations and ARK results.
- A biological analogy is a hypothesis generator, not proof of shared mechanisms.
- Prefer primary research papers for experimental claims; use reviews to map the field.
- Record DOI/arXiv identifiers, publication venue, version, access date and licence where relevant.
- Preserve negative results and failed replications.
- Never infer a brain mechanism from an ANN benchmark score alone, or an ANN mechanism from a biological correlation alone.

## How BAR connects to the other ARK stages

- **ARK-01 Discover:** collect and classify neuroscience, computational neuroscience and AI papers.
- **ARK-03 Stage:** build controlled computational environments and models for testing hypotheses.
- **ARK-05 Evaluate:** compare biological-inspired and conventional systems under matched conditions.
- **ARK-06 Reverse-Engineer:** investigate the internal mechanisms of artificial models.
- **ARK-08 Verify & Replay:** preserve configurations, data, code and reproducible results.
- **ARK-09 BAR:** own the cross-domain research questions and evidence synthesis.

**Boundary:** ARK-09 is a research programme. This addition creates literature coverage and a proposed experiment; it does not implement a biological neuron simulator or establish that any biological insight has improved ARK.

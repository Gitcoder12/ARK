# ARK Mechanistic Interpretability — Curated Literature Map

**Purpose:** A focused starting bibliography for ARK-06 (mechanistic interpretability), not an exhaustive survey or endorsement of every claim. The notes below are short research-orientation summaries; consult the linked papers for exact methods, assumptions, limitations and citation metadata.

## A. Circuit discovery and causal structure

### 1. Towards Automated Circuit Discovery for Mechanistic Interpretability
- **Authors:** Arthur Conmy, Augustine N. Mavor-Parker, Aengus Lynch, Stefan Heimersheim, Adrià Garriga-Alonso.
- **arXiv:** [2304.14997](https://arxiv.org/abs/2304.14997) (2023).
- **Why it matters:** Formalises parts of the circuit-discovery workflow and introduces automated methods for identifying connections between components, including ACDC.
- **ARK connection:** A natural baseline for comparing manually selected patching sites with automated circuit pruning/discovery. Reproduce on a known small task before extending to safety tasks.

### 2. Sparse Feature Circuits: Discovering and Editing Interpretable Causal Graphs in Language Models
- **Authors:** Samuel Marks, Can Rager, Eric J. Michaud, Yonatan Belinkov, David Bau, Aaron Mueller.
- **arXiv:** [2403.19647](https://arxiv.org/abs/2403.19647) (2024).
- **Why it matters:** Studies causal subgraphs over learned features rather than relying only on polysemantic neurons or attention heads.
- **ARK connection:** Helps motivate feature-level causal graphs and tests of whether feature interventions preserve task behaviour. Treat feature labels as hypotheses, not ground truth.

### 3. Transcoders Find Interpretable LLM Feature Circuits
- **Authors:** Jacob Dunefsky, Philippe Chlenski, Neel Nanda.
- **arXiv:** [2406.11944](https://arxiv.org/abs/2406.11944) (2024); published at NeurIPS 2024.
- **Why it matters:** Uses transcoders to approximate MLP computation with sparse feature pathways, enabling weights-based circuit analysis through MLP layers.
- **ARK connection:** A candidate route beyond head-only circuit analysis. Compare faithfulness and interpretability against the existing activation-patching workbench.

### 4. Scalable Circuit Learning for Interpreting Large Language Models
- **Authors:** Naiyu Yin, Dennis Wei, Tian Gao, Amit Dhurandhar, Karthikeyan Natesan Ramamurthy, Yue Yu.
- **arXiv:** [2606.16939](https://arxiv.org/abs/2606.16939) (2026).
- **Why it matters:** Proposes CircuitLasso, a sparse-regression approach intended to make circuit learning over SAE features more computationally scalable.
- **ARK connection:** Worth evaluating as a later, cost-aware alternative to large numbers of intervention-based searches. Verify the paper's benchmark scope and implementation before adopting it.

## B. Sparse features and internal representations

### 5. Interpreting Attention Layer Outputs with Sparse Autoencoders
- **arXiv:** [2406.17759](https://arxiv.org/abs/2406.17759) (2024).
- **Why it matters:** Applies SAEs to attention-layer outputs and investigates feature families and their use in circuit analysis.
- **ARK connection:** Directly relevant to expanding instrumentation beyond residual-stream activations. Read the paper's feature-quality and causal-validation sections carefully.

### 6. Language Model Circuits Are Sparse in the Neuron Basis
- **arXiv:** [2601.22594](https://arxiv.org/abs/2601.22594) (2026).
- **Why it matters:** Challenges the assumption that useful circuit analysis must always move from neurons to SAE features; reports sparse neuron-basis circuits on studied tasks.
- **ARK connection:** Include neuron-level attribution as a serious baseline rather than assuming SAE features are always superior. Compare on identical tasks and evaluation criteria.

## C. Causal evidence and intervention limits

### 7. What Can Activation Patching Actually Establish? Reachable-State Geometry and the Limits of Mechanistic Evidence
- **Authors:** Ankush Kadu, Ananth Kalyanasundaram, Aswanth Krishnan.
- **arXiv:** [2611.39166](https://arxiv.org/abs/2611.39166) (2026).
- **Why it matters:** Examines what single-site activation-patching measurements can and cannot identify, especially when candidate mechanisms interact.
- **ARK connection:** This is a high-priority methodological warning for ARK. Add multi-site interaction tests and reachable-state checks before treating isolated patch effects as a complete circuit explanation. Do not assume its theoretical results automatically transfer to every ARK model/task.

## D. Broad orientation

### 8. Mechanistic Interpretability for Neural Networks: Circuits, Sparse Features and Symbolic Reasoning
- **Authors:** Pranav Sawant, Jakub Krejčí.
- **arXiv:** [2607.07316](https://arxiv.org/abs/2607.07316) (2026).
- **Why it matters:** A broad overview of circuits, superposition, SAEs, transcoders, steering and causal interventions.
- **ARK connection:** Use as a map for terminology and references, not as a substitute for reading the primary research papers.

## Recommended ARK reading order

1. **Conmy et al. (2304.14997):** learn the circuit-discovery workflow and ACDC baseline.
2. **Attention-output SAEs (2406.17759):** understand feature decomposition beyond the residual stream.
3. **Transcoders (2406.11944):** study MLP-level feature circuits and faithfulness.
4. **Sparse Feature Circuits (2403.19647):** connect learned features to causal graphs.
5. **Activation-patching limits (2611.39166):** sharpen the evidence standard and test interaction effects.
6. **CircuitLasso (2606.16939) and neuron-basis circuits (2601.22594):** compare scalable and alternative circuit representations.
7. **Survey (2607.07316):** use as a cross-check for missing branches and references.

## Research gaps ARK can investigate

These are proposed questions, not claims of novelty. A literature review and careful comparison against existing work are required before claiming a gap.

- **Interaction-aware causal validation:** When do single-site patch effects fail to predict multi-site interventions on the same behaviour?
- **Evidence-calibrated circuit claims:** Can ARK attach calibrated confidence and explicit falsifiers to each step from decodability to causal relevance?
- **Shortcut-resistant feature evaluation:** Do candidate features survive identifier masking, lexical controls, template shifts and held-out task families?
- **Safety-behaviour transfer:** Do mechanisms found on simple, known tasks predict a narrowly defined safety failure on held-out prompts without simply tracking task difficulty?
- **Cost-aware reproducibility:** What is the smallest model, dataset and intervention set that reproduces a result with uncertainty bounds?

## Evidence and citation rules

- Treat arXiv preprints as preprints unless a peer-reviewed venue is explicitly verified.
- Check the latest arXiv version and official proceedings before citing publication status.
- Record access date, version, authors, title, identifier and venue/DOI when available.
- Do not present a paper's abstract as proof that its method works on ARK's models or tasks.
- Separate prior findings, ARK reproductions, and new ARK results in reports.
- No result in this bibliography establishes that ARK has solved mechanistic interpretability.

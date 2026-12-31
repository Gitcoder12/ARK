# ARK Mechanistic Interpretability Research Programme (2027)

**Status:** Research programme / design specification. This document does not claim that the proposed experiments have been implemented or validated on a pretrained language model.

## Mission

Build a reproducible, falsifiable workbench for investigating how transformer internals contribute to model behaviour, with a particular focus on whether internal signals are causally relevant to safety- and goal-related decisions.

The programme follows a pragmatic standard: an explanation is useful only to the extent that it survives controls and helps predict or change a specified behaviour. A probe score, activation visualisation, or plausible feature label is not by itself an explanation of the model's mechanism.

## Research foundations

### Neel Nanda — learning and reproduction pathway

Use Neel Nanda's public mechanistic-interpretability materials as the primary learning and reproduction curriculum:

- [Mechanistic Interpretability Quickstart](https://www.neelnanda.io/mechanistic-interpretability/quickstart-old)
- [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens), created by Neel Nanda, for inspecting activations and performing controlled interventions.
- The TransformerLens project links to the Indirect Object Identification (IOI) walkthrough, a mechanistic-interpretability paper reading list, a glossary/explainer, and concrete open problems.

ARK is independently implementing and evaluating this curriculum. This is not an affiliation, endorsement, or collaboration with Neel Nanda.

**Learning sequence:** transformer internals → activation caching → logit attribution → activation patching → path patching → feature analysis / sparse autoencoders → circuit-level hypotheses → task-relevant safety experiments.

### Dhyuti Nimmagadda et al. — methodological case studies

Two NeurIPS 2026 workshop papers by Sree Dhyuti Nimmagadda and co-authors provide especially relevant methodological lessons. ARK should treat them as research references and reproduce or extend their claims independently, not imply that their authors are involved in ARK.

1. **“Same Score, Different Evidence: Decodability, Surface Sufficiency, and Causal Relevance in Code Models”** — NeurIPS 2026 InterpScience Workshop.  
   [Paper / research page](https://astriolabs.com/index/same-score-different-evidence)

   The paper separates three different claims:
   - **Decodability:** a probe can recover information from a model's activations.
   - **Surface sufficiency:** a model-free baseline using visible source text may predict the same label just as well.
   - **Causal relevance:** intervening on an internal state changes a specified behavioural outcome.

   Its case studies show why high probe accuracy alone is insufficient: local source syntax can explain high scores; a role-conditioned renaming intervention can introduce a lexical shortcut; and a specified residual-state patching test can fail its causal-relevance gate. ARK should adopt the discipline of pairing every interpretability claim with a comparator, matching unit, uncertainty estimate, and falsifier.

2. **“Apparent Cross-Language Invariance Reflects Shared Identifiers in Parallel Programs”** — NeurIPS 2026 LP4FM Workshop.  
   [Paper / research page](https://astriolabs.com/index/cross-lang-invariance)

   The paper studies how shared variable names in parallel programs can make cross-language probe transfer look more language-independent than the evidence warrants. It compares identifier-inclusive and occurrence-excluded readouts, model-free surface baselines, and untrained controls. The central lesson for ARK: cross-language transfer is not evidence of an abstract, language-independent representation unless identifier leakage and readout choices are controlled.

## Existing ARK foundation

The current project status describes an existing mechanistic-interpretability workbench under `src/ark/interp/`, including an activation cache, logit lens, and denoising/noising causal patching on a synthetic NumPy transformer. The documented synthetic test reports recovery of a planted head and rejection of a dummy control.

That is a useful implementation-level foundation, but it is not yet evidence about a pretrained frontier or open-weight language model. The existing status explicitly marks real GPT-2/Pythia experiments as needing external validation. Preserve that distinction in all reports.

## Programme architecture — ARK-06

Keep this work inside the existing ARK-06 Reverse-Engineer stage. Extend existing modules before creating parallel frameworks.

| Workstream | Purpose | Evidence required |
|---|---|---|
| ARK-06.1 Instrumentation | Cache residual stream, attention head outputs, MLP outputs and selected token positions | Reproducible activation shapes, model/revision/tokenizer metadata, deterministic cache hashes |
| ARK-06.2 Attribution | Logit lens and direct logit attribution for a named target behaviour | Baseline, attribution completeness / residual accounting, token-position specification |
| ARK-06.3 Causal interventions | Denoising, noising, activation patching and path patching | Matched clean/corrupt pairs, bidirectional effects, sham/random-site controls |
| ARK-06.4 Feature analysis | Probe and SAE-based feature discovery where justified | Feature stability, reconstruction metrics, controls for polysemanticity and dataset leakage |
| ARK-06.5 Evidence controls | Surface baselines, identifier masking, renaming, untrained controls and split hygiene | Claim-specific comparator, paired uncertainty, explicit confound analysis |
| ARK-06.6 Safety relevance | Test whether identified mechanisms predict or causally affect a bounded unsafe/goal-drift behaviour | Held-out behavioural prediction and controlled intervention; no broad alignment claims |

## First research benchmark: evidence ladder

For each target behaviour, ARK must report the following as separate results.

1. **Behaviour exists:** establish a reproducible behavioural gap between matched prompt or task conditions.
2. **Signal is decodable:** train a simple probe on frozen activations using problem-level or source-level disjoint splits.
3. **Surface baseline:** compare against model-free baselines using visible text, including masked-identifier controls where relevant.
4. **Robustness:** test random renaming and carefully designed role-independent renaming; document when an intervention itself leaks the label.
5. **Causal test:** intervene on the proposed component and measure the pre-specified behavioural outcome in both directions, with sham and random-component controls.
6. **Generalisation:** evaluate on held-out templates, tasks, and (where relevant) programming languages.
7. **Reproducibility:** register configuration, seeds, model and tokenizer revisions, data hashes, intervention sites, exclusions, uncertainty intervals, and compute cost.

A result may pass one rung and fail the next. Do not collapse the ladder into a single “interpretability score”.

## Initial experiments

### Experiment A — probe versus surface sufficiency

- Select one narrow, objectively labelled behaviour or code property.
- Train a linear probe on frozen activations.
- Build a model-free surface baseline with matched examples.
- Use problem-clustered bootstrap intervals and a predeclared comparison.
- Report decodability separately from any claim that the model uses the decoded information.

### Experiment B — identifier and lexical shortcut audit

- Use parallel or semantically equivalent examples with shared identifiers where applicable.
- Compare identifier-inclusive and occurrence-excluded activation readouts.
- Compare against a model-free surface classifier.
- Use label-independent renaming as the primary control; treat role-conditioned renaming as a deliberate leakage demonstration, not proof of semantic robustness.
- Keep problem groups disjoint across train, validation and test.

### Experiment C — causal patching on a known behaviour

- Begin with a small, accessible pretrained model and one narrow task.
- Define clean and corrupted prompts that differ in one controlled factor.
- Specify the target logit or behavioural metric before running the intervention.
- Patch the proposed component in both directions; include random-site and sham-patching controls.
- Report absolute effects, uncertainty intervals, recovery relative to the matched behavioural gap, and failures.
- Do not infer a full circuit from one successful patch.

### Experiment D — safety-relevant mechanism hypothesis

Only after A–C work reliably, test a bounded ARK behaviour such as goal drift under reward conflict. Ask whether an internal signal predicts the failure on held-out cases and whether a targeted intervention changes that failure without merely breaking task competence. This is a research hypothesis, not an assumption that a single neuron or feature represents “deception”, “intent”, or “alignment”.

## Reporting contract

Every experiment record should include:

- research question and falsifiable hypothesis;
- model, exact revision, tokenizer, dtype, device and library versions;
- dataset source, licence, hashes, split unit and leakage checks;
- prompt/template set, seeds, exclusions and sample counts;
- layers, heads, token positions, hook names and intervention magnitudes;
- baseline and negative controls;
- primary metric, uncertainty method and predeclared decision rule;
- runtime, peak memory and estimated/API compute cost;
- raw outputs, analysis code and registry/artifact hashes;
- limitations and the strongest claim the evidence actually supports.

Negative, null and failed-control results must be retained. Do not silently tune thresholds after seeing test results.

## 2027 execution order

1. **Reproduce:** follow the Neel Nanda quickstart and reproduce one established small-model result using TransformerLens.
2. **Validate ARK's existing synthetic workbench:** keep synthetic tests labelled as synthetic; verify intervention math and controls.
3. **Run the evidence ladder:** complete one probe-versus-surface experiment and one identifier/readout audit.
4. **Run a pretrained-model causal experiment:** use one small model, one task, one intervention family; record hardware and cost.
5. **Connect to ARK safety evaluations:** only promote mechanisms that survive held-out tests and causal controls.
6. **Publish responsibly:** report what was measured, what failed, what remains unknown, and release reproducible artifacts where licences permit.

## Resource and safety constraints

- Default to local, small, open-weight models and cached datasets; no paid API calls are required for the initial curriculum.
- Download model weights only after checking available disk space, RAM/VRAM, licence, and expected runtime.
- Make experiments opt-in; never run unbounded sweeps or silently download large models.
- Do not use interpretability findings as an automatic permission to execute tools or override ARK's existing safety gates.
- Treat feature labels and model-generated explanations as hypotheses until independently validated.
- No claim that ARK has “solved” mechanistic interpretability. The goal is measurable progress on narrow, useful, falsifiable problems.

## Primary references

- Neel Nanda, [Mechanistic Interpretability Quickstart](https://www.neelnanda.io/mechanistic-interpretability/quickstart-old).
- [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens).
- Sree Dhyuti Nimmagadda et al., [Same Score, Different Evidence](https://astriolabs.com/index/same-score-different-evidence), NeurIPS 2026 InterpScience Workshop.
- Sree Dhyuti Nimmagadda et al., [Apparent Cross-Language Invariance Reflects Shared Identifiers in Parallel Programs](https://astriolabs.com/index/cross-lang-invariance), NeurIPS 2026 LP4FM Workshop.


## Research attribution and independence

ARK acknowledges prior work as intellectual foundations and methodological references. In particular:

- **Neel Nanda**: ARK uses his public mechanistic-interpretability teaching materials as a learning and reproduction pathway, and cites the TransformerLens ecosystem for transformer inspection and intervention tooling. TransformerLens was created by Neel Nanda; use of the software must follow the repository's current licence and citation guidance.
- **Sree Dhyuti Nimmagadda and co-authors**: ARK studies and cites the two NeurIPS 2026 workshop papers listed above. Their distinctions between decodability, surface sufficiency and causal relevance, and their analysis of shared-identifier confounds, inform ARK's experimental controls.

These are citations to prior work, not acknowledgements of direct project contributions. **No affiliation, collaboration, review, endorsement, or approval by any cited researcher is claimed or implied.** ARK's implementations, experiments, interpretations and conclusions are independently produced and must be labelled as such.

For every future addition, cite the original paper or official project page close to the relevant claim. Clearly distinguish (1) prior published findings, (2) ARK reproductions, and (3) new ARK hypotheses/results. Do not copy substantial prose, figures, tables, or code without checking the applicable copyright, licence and permission requirements. Bibliographic citation does not replace software-licence compliance.

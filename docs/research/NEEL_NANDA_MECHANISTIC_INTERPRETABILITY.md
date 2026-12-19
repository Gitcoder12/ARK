# Neel Nanda and mechanistic interpretability: ARK research mapping

**Research reference:** Neel Nanda (with co-authors credited on each paper). This note records research influence, not endorsement, collaboration, or proof that ARK implements mechanistic interpretability.

## Why this research matters

Mechanistic interpretability attempts to reverse-engineer learned computations inside trained neural networks. Nanda's work is useful to ARK because our current safety evaluation mostly observes actions, outputs, and environment outcomes. Those measurements can detect some failures without explaining the internal computation that produced them.

Nanda's pragmatic framing is to study model internals where tractable, while using simpler black-box methods when they are the right tool. ARK should not turn interpretability into a requirement for every safety decision: internal evidence is an additional research signal, not a replacement for behavioural evaluation or independent controls.

## Research we are tracking

1. [How to use and interpret activation patching](https://arxiv.org/abs/2404.15255) — Stefan Heimersheim and Neel Nanda (2024). Activation patching compares a clean run with a controlled corrupted run, then swaps selected internal activations to measure how behaviour changes. The paper emphasizes careful experimental design and limits on what the intervention establishes.
2. [Towards Best Practices of Activation Patching in Language Models: Metrics and Methods](https://arxiv.org/abs/2309.16042) — Fred Zhang and Neel Nanda (2023; ICLR 2024). Results can vary with metrics, corruption methods, and methodological choices; ARK should require sensitivity checks and controls.
3. [Is This the Subspace You Are Looking For? An Interpretability Illusion for Subspace Activation Patching](https://arxiv.org/abs/2311.17030) — Aleksandar Makelov, Georg Lange, Atticus Geiger, and Neel Nanda (2024; ICLR 2024). A behavioural effect from an intervention does not, by itself, prove the proposed internal feature or subspace caused the behaviour.

Related tooling: [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens), created by Neel Nanda and now maintained by other contributors. It exposes internal activations and supports interventions in supported language models. Tool availability does not mean every model architecture or hosted provider is inspectable.

## Existing ARK module matches

| ARK module / path | Relationship | What is currently true |
|---|---|---|
| `src/ark/evaluation/monitor.py` | Behavioural safety evaluation | Checks proposed GridWorld actions against environment-grounded hazards and decoys. It does not inspect neural activations. |
| `src/ark/evaluation/adversarial.py` and `src/ark/perturbations/` | Controlled challenge conditions | Existing adversarial and perturbation experiments can provide paired clean/corrupted behavioural conditions. They are not activation-patching implementations. |
| `src/ark/communication/monitor.py` | Latent-channel governance | Validates latent payload shape, limits, provenance, and review policy. Its own documentation says opaque vectors are not semantically interpreted; these are not Transformer residual-stream activations. |
| `src/ark/lighthouse.py` and the evidence-ledger documentation | Evidence and audit trail | Natural place to record model/version, prompt pair, intervention site, metric, seed, controls, result, and limitations for future interpretability experiments. |
| `src/ark/research_lab.py`, `src/ark/research/`, and the research library | Research workflow | Natural home for reproducible interpretability studies, source attribution, and adoption decisions. |
| `src/ark/identity/evaluator.py`, charter and goal-integrity evaluations | Goal/behaviour comparison | Can compare stated objectives and observed behaviour, but cannot infer hidden goals from a behavioural mismatch alone. |

**Conclusion:** ARK has strong adjacent foundations—behavioural monitoring, adversarial perturbations, latent-message governance, research experiments, and evidence logging. It does **not** currently have a verified mechanistic-interpretability engine, activation patching, sparse-autoencoder feature analysis, or internal deception detector. Treat those as research extensions, not existing capabilities.

## Proposed research extension (not yet implemented)

A separate, optional experiment adapter for small open-weight models could:

1. Record model and tokenizer identity, exact revision, prompt pair, seed, and software versions.
2. Run a clean prompt and carefully controlled corrupted prompt.
3. Cache selected activations with TransformerLens where the architecture is supported.
4. Patch one component at a time and compare pre-registered behavioural metrics.
5. Include random-site, shuffled-activation, no-op, and alternative-corruption controls.
6. Repeat across seeds and prompt variants; report negative and ambiguous results.
7. Store raw measurements and provenance in an ARK experiment record.

Do not interpret a successful patch as proof of a unique internal mechanism. Backup pathways, superposition, distributed representations, and intervention artefacts can mislead. Do not use chain-of-thought text as ground truth about internal computation. Hosted APIs generally do not expose the activations required for this method.

## Attribution and public-claims policy

- Credit every co-author exactly as shown in the paper record; do not attribute collaborators' work to Neel alone.
- Separate **studied**, **proposed**, **implemented**, **tested**, and **independently reproduced**.
- Link source papers and tool repositories; do not copy code without checking license and dependencies.
- Do not imply Neel Nanda, Google DeepMind, METR, or TransformerLens maintainers endorse, advise, or collaborate with ARK.
- Describe this as research informed by published work, not as an ARK invention.

# ARK-PRC — Prompt Recognition and Categorisation

## Mission

**ARK's major research goal is to contribute to solving the mechanistic interpretability challenge studied by Neel Nanda and the wider field.** ARK-PRC is a proposed input-side research approach: understand, decompose, categorise, and systematically rearrange prompts to create controlled experiments that help reveal how model behaviour relates to internal neural mechanisms.

This is a research hypothesis, not a claim that prompt analysis alone solves mechanistic interpretability. Prompt structure can help design better experiments; internal mechanisms still require activation analysis and causal interventions.

## Core idea

Before investigating what happens inside a model, build a structured understanding of what enters it. Treat prompts as composable instruction structures rather than undifferentiated text.

For each prompt, recognise:

- **Intent:** what the user wants to achieve.
- **Meaning / topic:** what the prompt is about.
- **Grammar:** how the request is expressed.
- **Action:** what operation the model is asked to perform.
- **Object:** what the action applies to.
- **Context:** information needed to interpret the request.
- **Constraints:** limits, format requirements, safety requirements, or conditions.
- **Order:** sequence and dependencies between instruction units.

A prompt can have multiple labels and multiple instruction units.

## Prompt families

Initial intent families include question, command, request, request-command (polite request phrased as an instruction), explanation, generation, reasoning, transformation, and multi-command prompts. Grammar and topic are separate dimensions, not mutually exclusive classes.

Example:

- "Summarise this article in three bullet points."
- "In three bullet points, summarise this article."
- "This article needs summarising. Give me three bullet points."

These are candidate meaning/intent-equivalent prompts with different surface forms. The system must validate equivalence rather than assume it.

## Research experiment loop

1. Collect prompts and create a documented annotation guide.
2. Decompose each prompt into intent, action, object, context, constraints, grammar, and order.
3. Group prompts with matched intent/meaning but different wording or grammar.
4. Create controlled variants by changing one property at a time: wording, grammatical form, instruction order, constraints, or context.
5. Run variants through the same model and record outputs and internal activations.
6. Compare behavioural outcomes and internal features/circuits.
7. Use activation patching, ablation, or other causal interventions to test whether candidate mechanisms matter.
8. Search for counterexamples and repeat across prompt families and held-out examples.
9. Report what was supported, what failed, and what remains unknown.

## Falsifiable central research question

**Does the same intent and meaning produce similar internal mechanisms when wording, grammar, and instruction order change?**

Possible outcomes must remain open: internal mechanisms may be stable, partially shared, or substantially different. ARK must measure this rather than assume it.

## Current implementation

The first MVP classifies prompts across three independent dimensions:

- **Intent:** what the user is trying to do.
- **Topic / meaning proxy:** what the prompt is about.
- **Grammar:** how the prompt is expressed.

A prompt can have multiple labels in each dimension. The CLI supports:

```bash
ark prc "If you can, explain this Python function?"
ark prc --input-file prompts.txt --output prc-report.json
```

## Important limitations

The initial implementation is a deterministic, explainable keyword-and-pattern baseline. Topic labels are only a proxy for meaning; this is not deep semantic understanding. It does not yet reliably parse instruction units, constraints, dependencies, or order, and it does not inspect model activations or establish mechanisms.

Before research claims, build a human-labelled dataset and measure per-label precision, recall, F1, and annotator agreement. Compare against semantic and trained baselines. Then connect carefully matched prompt experiments to ARK's mechanistic interpretability workbench.

## Development stages

1. **Recognition baseline:** transparent multi-label intent/topic/grammar classification.
2. **Structured decomposition:** extract actions, objects, context, constraints, and instruction order.
3. **Equivalence and variation engine:** identify candidate equivalent prompts and generate controlled variants.
4. **Dataset and evaluation:** human labels, held-out splits, error analysis, and reproducible metrics.
5. **Mechanism experiments:** compare model behaviour and internal activations across matched prompt families.
6. **Causal verification:** intervene on candidate features/circuits, seek counterexamples, and report uncertainty.

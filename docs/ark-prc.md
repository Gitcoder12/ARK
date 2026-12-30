# ARK-PRC — Prompt Recognition and Categorisation

ARK-PRC groups prompts across three independent dimensions:

- **Intent:** what the user is trying to do (ask, explain, generate, reason, act).
- **Topic / meaning proxy:** what the prompt is about (programming, science, health, etc.).
- **Grammar:** how the prompt is expressed (question, imperative, conditional, negative, declarative).

A prompt can have multiple labels in each dimension. For example, "If you can, explain this Python function?" can be conditional + question, explanation-seeking, and programming-related.

## Quick start

```bash
ark prc "If you can, explain this Python function?"
ark prc --input-file prompts.txt --output prc-report.json
```

The input file accepts one prompt per line. Blank lines are ignored. Output is JSON.

## Important limitations

The initial implementation is a deterministic, explainable baseline using keyword and grammar patterns. Topic labels are only a proxy for meaning; this is not a deep semantic classifier. It does not inspect model activations or establish mechanistic explanations. Measure precision/recall against a human-labelled dataset before making research claims.

## Research path

1. Build a human-labelled prompt dataset and annotation guide.
2. Measure per-label precision, recall, F1, and multi-label agreement.
3. Add semantic embeddings or a trained classifier as a separately evaluated backend.
4. Compare prompts with different wording but matched intent/topic/grammar.
5. Feed carefully selected prompt pairs into ARK's mechanistic interpretability experiments.

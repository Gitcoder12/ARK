# ARK AI Capability Levels

ARK's AI Capability Tracker measures **observed performance**, not how much a model
has learned from the internet, how much training data it contains, or whether a
provider updates its weights from prompts.

## What it records

Each evaluation records the provider, exact model/version label, benchmark version,
task category, difficulty (1–5), human-reviewed pass/fail result, token counts if
available, and timestamp. It deliberately does not store prompt or response text.

## Levels

A model needs at least five recorded evaluations across at least three task
categories before receiving a provisional level. The score is difficulty-weighted: passed task difficulty points divided by
all task difficulty points.

- Level 1 — Emerging: 40–54.9
- Level 2 — Developing: 55–69.9
- Level 3 — Capable: 70–81.9
- Level 4 — Advanced: 82–91.9
- Level 5 — Strong: 92–100

Below 40 remains Unmeasured. The next recommended task difficulty (1–5) adapts
from the latest five outcomes in each category: consistent success raises difficulty,
repeated failure lowers it, and mixed results hold the level steady. Always display the sample count, benchmark version,
category coverage and provisional status beside the level. A level is only valid
for the benchmark suite and model version tested.

## Important limits

More prompts, tokens, context, or retrieved documents mean more observed exposure
or usage; they do not prove that model weights changed or that the model learned
permanently. Most deployed LLM inference calls do not update model weights.
A model can appear stronger because of better tools, retrieval, system prompts,
or a newer model version. Keep these variables separate in experiments.

Use fixed benchmark sets, hidden holdout tasks, repeated runs, and versioned
rubrics to compare models fairly. Never compare scores from different suites as
if they were one universal intelligence scale.

# ARK Cognition

ARK Cognition is a local-first learning-support module for AI-assisted work.

Its operating principle is **AI can accelerate execution while the human retains
understanding and agency**. It records observable behaviours, not intelligence:
whether a task used AI, whether the person attempted it independently, whether
they wrote an explanation in their own words, and whether they later retrieved
the knowledge successfully.

## Quick start

```python
from ark.cognition import CognitionTracker

tracker = CognitionTracker()
task = tracker.record_work(
    "Implement a repository health scanner",
    ai_assisted=True,
    attempted_independently=True,
    explanation="The scanner walks project files and derives transparent hygiene signals.",
    confidence=4,
)
print(tracker.summary())
print(tracker.due_reviews())
tracker.record_recall(task["event_id"], successful=True)
```

Reviews are scheduled at 1, 3 and 7 days. The caller records recall success
after the person attempts to explain or reproduce the concept without looking
at the answer.

## Design boundaries

- No model calls, telemetry, browser monitoring or background surveillance.
- Data stays in a local JSON ledger under `~/.ark/cognition/events.json` by default.
- The ledger path can be overridden for tests or explicit user-controlled storage.
- No single "brain rot" score: metrics are separate behavioural indicators.
- This is a learning aid, not a clinical or cognitive assessment.

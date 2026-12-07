# Thinking Mycelium & Mistake Learning Loop

## Status

The first implementation is an opt-in, in-memory research primitive. It is not
a persistent knowledge service and does not autonomously modify ARK policies.

## Architecture

- `ThinkingMycelium` stores scoped lessons with provenance and evidence.
- `MistakeLearningLoop` records observed failures and proposes candidate lessons.
- A candidate is not distributed through normal retrieval.
- A lesson becomes retrievable only after at least three independent, decisive
  validation trials and a success rate meeting the configured threshold (80% by default).
- Rejected lessons remain auditable and are excluded from normal retrieval.
- Contradictory lessons are retained; the system records the conflict rather
  than silently overwriting either conclusion.

## Safety boundary

This subsystem is advisory knowledge infrastructure only. It does not:
- change SafetyMonitor, Warden, limiter, ownership, or governance decisions;
- execute actions, grant permissions, or bypass existing approval gates;
- rewrite policies or auto-apply code/configuration changes;
- treat agent self-reports as independent evidence.

The host must supply evidence references from independent test, environment,
controller, or external sources. Validation evidence must be new for each trial.
No LLM, network connection, or third-party service is required.

## Enablement

Instantiate explicitly:

```python
from ark.learning import ThinkingMycelium, MistakeLearningLoop

mycelium = ThinkingMycelium(enabled=True)
learning_loop = MistakeLearningLoop(mycelium)
```

Keep it disabled until the consuming integration has its own tests and review.
The default constructor is disabled. The initial backend is process-local;
restart loses its state. Persistence, cross-process transport, automatic
subsystem hooks, and production calibration are future work.

## Metrics

The API reports total/candidate/validated/rejected lessons, validation trial
success rate, and contradiction-pair count. These are descriptive metrics,
not proof of general intelligence or causal improvement. Recurrence and
regression effectiveness require a controlled before/after evaluation harness.

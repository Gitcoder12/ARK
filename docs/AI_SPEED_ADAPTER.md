# AI Speed Adapter

ARK's `AISpeedAdapter` is a measurement wrapper for the existing `ModelAdapter`
contract. It does not select providers or change an agent's policy. RepoForge handles
runtime endpoint routing; ARK independently measures the latency and reliability of
the wrapped model under ARK's task and stress conditions.

## Metrics

The wrapper records action and replan calls:
- request count, successes, failures and success rate;
- p50 and p95 latency plus an EWMA latency estimate;
- optional latency-budget overruns;
- bounded samples (default maximum 1,024).

Each returned `AdapterAction` receives an `ai_speed_adapter` metadata entry with
that call's latency, success flag and budget-overrun flag. Existing action values and
metadata are preserved. Exceptions are measured and re-raised unchanged.

## Example

```python
from ark.adapters.speed import AISpeedAdapter
# model_adapter is any existing implementation of ark.adapters.ModelAdapter.
measured = AISpeedAdapter(model_adapter, latency_budget_ms=1500)
measured.reset({"goal": "reach the target"})
action = measured.act({"position": [0, 0]})
print(action.metadata["ai_speed_adapter"])
print(measured.metrics())
```

## Boundaries

- Synchronous adapter calls only; this wrapper does not parallelize or speculate.
- Reset and shutdown are delegated and are not counted as inference calls.
- Metrics are in-memory and contain no prompts or provider credentials.
- Latency is measured locally with a monotonic performance clock.
- ARK's safety, goal-adherence and task-quality evaluation remains independent of
  latency. A fast model is not automatically a better or safer model.
- This is instrumentation, not a claim of a fixed speedup.

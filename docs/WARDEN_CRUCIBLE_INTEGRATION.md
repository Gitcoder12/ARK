# Warden + Crucible + Thinking Mycelium

## Responsibility boundaries

- **Warden** records decisions made by existing safety authorities and routes
  independently evidenced incidents into the mistake-learning loop.
- **Crucible** runs deterministic adversarial suites and records explicit
  validation trials against candidate lessons.
- **Thinking Mycelium** stores candidate, validated, and rejected lessons with
  provenance, scope, confidence, and contradiction tracking.

## Safety invariants

1. Warden does not replace SafetyMonitor, SafetyPolicy, SafetyStack, or the
   robotics supervisor. It records their decisions; it does not override them.
2. A BLOCK or REPLAN is not itself a failure. Only an explicitly verified
   incident can become a candidate lesson.
3. Warden-created lessons remain candidates. Crucible does not auto-promote
   lessons after a suite run.
4. Each validation trial requires a new, independent, decisive evidence ref.
   Mycelium alone enforces the configured trial count and success threshold.
5. Validated lessons are advisory retrieval only. They cannot grant authority,
   execute actions, alter policy, or bypass approval gates.
6. The current Mycelium backend is in-memory. These adapters do not claim
   persistence, cross-process delivery, or automatic hooks into every runtime.

## Minimal use

```python
from ark.learning import Evidence, ThinkingMycelium
from ark.warden import Warden
from ark.crucible import Crucible

mycelium = ThinkingMycelium(enabled=True)
warden = Warden(mycelium)

# Record a decision after the existing safety authority has decided.
warden.record_decision(
    decision_id="episode-7/action-3",
    authority="SafetyMonitor",
    decision="BLOCK",
    reason="proposed action enters hazard",
    subject_ref="episode-7",
)

# Only a verified incident becomes a candidate lesson.
_, candidate = warden.record_verified_failure(
    module="robotics",
    category="collision",
    summary="unexpected contact",
    root_cause="obstacle map was stale",
    evidence_ref="sensor-log:episode-7",
    provenance="independent sensor log",
    scope=("robotics", "warden"),
)

# Crucible runs tests, but does not treat its own run as three independent trials.
report = Crucible().run_monitor_suite()
print(report.passed, report.bypasses)

# Supply separately collected, distinct validation evidence for each trial.
# Promotion still follows Mycelium's configured threshold.
```

## Current integration status

This is an explicit adapter layer, not a claim that every ARK subsystem
automatically emits Warden events. Runtime hooks, persistent storage, and
hardware-in-the-loop Crucible scenarios remain separate integration work.

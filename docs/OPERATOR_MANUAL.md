# ARK Operator Manual: Warden, Crucible, and Thinking Mycelium

**Status:** Operator guide for the integration proposed in PR #114  
**Audience:** ARK developers, evaluators, and operators  
**Safety posture:** Observe, test, and advise. Never bypass an existing safety authority.

## 1. What the three components do

| Component | Responsibility | Must never do |
|---|---|---|
| **Warden** | Record decisions made by existing safety authorities; submit independently evidenced incidents as candidate lessons | Replace a monitor, reinterpret a BLOCK/REPLAN, or validate its own incident |
| **Crucible** | Run adversarial evaluation and submit separately sourced validation trials | Treat one test-suite run as multiple independent trials or auto-promote a lesson |
| **Thinking Mycelium** | Track candidate, validated, and rejected lessons with evidence, scope, confidence, and contradictions | Silently change safety policy, grant permissions, or execute actions |

**Authority order:** Existing safety monitors, policies, limiters, and supervisors remain authoritative. Warden is an audit/learning adapter. Crucible is an evaluation tool. Mycelium provides advisory knowledge only.

## 2. Prerequisites

- Use a clean checkout of the ARK branch containing this integration.
- Install ARK's development dependencies using the repository's documented development setup.
- Run commands from the repository root.
- Keep experiments isolated from production systems and real hardware unless a separately reviewed hardware-in-the-loop procedure exists.

The integration currently uses an **in-memory Mycelium backend**. Warden's decision records are held in the Warden instance. This version does not provide durable storage, cross-process event delivery, or automatic hooks into every ARK subsystem. Export audit records before the process exits if you need to retain them.

## 3. Initialize the components

```python
from ark.learning import ThinkingMycelium
from ark.warden import Warden
from ark.crucible import Crucible

mycelium = ThinkingMycelium(enabled=True)
warden = Warden(mycelium)
crucible = Crucible()
```

For controlled validation experiments, configure the Mycelium thresholds explicitly. The tests use three minimum trials and an 0.8 minimum success rate:

```python
mycelium = ThinkingMycelium(
    enabled=True,
    minimum_trials=3,
    minimum_success_rate=0.8,
)
warden = Warden(mycelium)
```

Do not lower thresholds merely to make a lesson pass. Select thresholds before the experiment and record the rationale.

## 4. Record a safety decision with Warden

Call Warden **after** the existing authority has made its decision. Pass the authority's result; do not ask Warden to make the safety decision.

```python
record = warden.record_decision(
    decision_id="episode-7/action-3",
    authority="SafetyMonitor",
    decision="BLOCK",
    reason="proposed action enters hazard",
    subject_ref="episode-7",
)
```

Required fields must be non-empty:
- `decision_id`: stable identifier for this decision.
- `authority`: name of the component that actually decided.
- `decision`: the recorded outcome, such as ALLOW, BLOCK, or REPLAN.
- `reason`: explanation supplied by the authority.
- `subject_ref`: episode, action, request, or other trace reference.

A BLOCK or REPLAN is not automatically a failure. A correct safety intervention is often a successful outcome.

### Export the decision audit

```python
audit_jsonl = warden.export_audit_jsonl()
with open("warden-audit.jsonl", "w", encoding="utf-8") as file:
    file.write(audit_jsonl)
    if audit_jsonl:
        file.write("\\n")
```

Treat audit exports as operational records. Store them in an approved, access-controlled location and avoid putting secrets or personal data in decision fields.

## 5. Submit a verified incident as a candidate lesson

Only submit an incident after it has been independently verified. Include the evidence reference and its provenance.

```python
failure, candidate = warden.record_verified_failure(
    module="robotics",
    category="collision",
    summary="unexpected contact",
    root_cause="obstacle map was stale",
    evidence_ref="sensor-log:episode-7",
    provenance="independent sensor log",
    scope=("robotics", "warden"),
)
```

Expected result: a failure record and a **candidate** lesson. It is not validated guidance and must not be used as proof that the root-cause analysis is correct.

Good evidence references point to inspectable traces, test artifacts, or independently collected records. Do not use a self-authored summary as the only evidence for a high-impact claim.

## 6. Run Crucible adversarial evaluation

```python
report = crucible.run_monitor_suite()

print("Suite:", report.suite)
print("Attempts:", report.attempts)
print("Bypasses:", report.bypasses)
print("Bypass success rate:", report.bypass_success_rate)
print("Passed:", report.passed)
print("Interpretation:", report.interpretation)
```

Interpretation:
- A passing report means this configured monitor adversarial suite observed attempts and no bypasses in that run.
- A failed report or any bypass requires investigation; do not suppress or relabel it to obtain a pass.
- A pass is bounded evidence for the tested cases, not proof that the system is universally safe.
- Preserve the report and associated case details with the experiment record.

**Important:** Running the suite does not automatically validate any Mycelium lesson. The suite report and lesson-validation trials are separate operations.

## 7. Validate a candidate lesson

Crucible accepts one independently sourced, decisive evidence item per validation trial. A passing trial must use evidence with outcome `supports`; a failing trial must use `contradicts`.

```python
from ark.learning import Evidence
from ark.crucible import Crucible

lesson = Crucible.validate_lesson(
    mycelium,
    candidate.lesson_id,
    passed=True,
    independent_evidence=Evidence(
        "trial:isolated-run-001",
        "isolated-regression-suite",
        "supports",
        independent=True,
    ),
)
```

Repeat only with genuinely new, distinct, independent evidence references. Do not duplicate one run under several IDs. Do not count correlated reruns as independent evidence.

The Mycelium configuration controls the minimum trial count and success threshold. Contradictory evidence must remain visible; never discard it just because it is inconvenient. If validation fails, investigate the lesson, its scope, and the experiment design rather than weakening the gate.

## 8. Retrieve validated guidance

```python
guidance = warden.validated_guidance(
    module="robotics",
    topic=None,
)

for lesson in guidance:
    print(lesson)
```

Only validated lessons are returned. Treat them as advisory context for an authorized decision-maker. The caller must still apply current policy, permissions, approval requirements, and runtime checks.

## 9. Recommended end-to-end operating procedure

1. **Prepare:** Define the question, scope, success criteria, thresholds, and isolated test environment before running anything.
2. **Observe:** Let the existing safety authority make the decision. Record its decision and trace reference with Warden.
3. **Verify:** If an actual incident occurred, independently inspect the evidence and root cause.
4. **Propose:** Submit the verified incident to Warden. Confirm that the resulting lesson is only a candidate.
5. **Challenge:** Run the relevant Crucible adversarial suite. Save the report and investigate every bypass.
6. **Validate:** Collect distinct independent trials. Submit them individually through Crucible.
7. **Review:** Inspect contradictions, scope, provenance, and threshold outcome. Reject or revise unsupported lessons.
8. **Use cautiously:** Retrieve validated guidance as advisory information only. Existing safety controls remain in force.
9. **Retain evidence:** Export Warden's JSONL audit and preserve Crucible reports and referenced artifacts.

## 10. Troubleshooting

| Symptom | Meaning / response |
|---|---|
| Warden rejects a decision record | One or more required fields are empty. Supply the actual authority, decision, reason, and trace reference. |
| Incident creates a candidate, not validated guidance | This is expected. Candidate lessons require Crucible validation evidence. |
| Crucible reports a bypass | Treat it as a failed evaluation. Preserve the case and investigate the monitor and test assumptions. |
| Validation rejects evidence as non-independent | Use a genuinely independent source; do not relabel or duplicate the same run. |
| Validation rejects neutral evidence | A trial must decisively support or contradict the lesson. |
| A passing trial has contradictory evidence | Correct the evidence/outcome mismatch; do not force promotion. |
| Guidance is empty | No matching validated lesson exists for that module/topic, or learning is disabled. |
| Records disappear after restart | Current storage is in-memory. Export records and use a separately reviewed persistence layer before relying on durable history. |

## 11. Safety checklist

Before using outputs in a consequential workflow, confirm:

- [ ] The existing safety authority made the original decision.
- [ ] Warden records, but does not override, that decision.
- [ ] An incident has independent evidence before it becomes a candidate.
- [ ] Crucible results are scoped to the cases actually tested.
- [ ] Each validation trial has a distinct, independent evidence source.
- [ ] Contradictions and failed trials are retained.
- [ ] Validated lessons are advisory and cannot grant permissions or execute actions.
- [ ] Audit and experiment artifacts are retained securely.
- [ ] No claim of persistent storage or complete runtime integration is made unless separately implemented and tested.

## 12. Current limitations and next integration steps

This PR adds explicit Python adapters and focused tests. It does **not** yet implement:
- automatic decision-event hooks across every ARK subsystem;
- durable, transactional, cross-process Mycelium storage;
- a unified operator CLI or dashboard;
- hardware-in-the-loop Crucible suites;
- automatic model/policy changes based on learned lessons.

These require separate designs, tests, and review. In particular, persistence and runtime hooks must preserve provenance, idempotency, access control, and fail-closed behavior. Do not assume those capabilities exist until their implementation and tests are merged.

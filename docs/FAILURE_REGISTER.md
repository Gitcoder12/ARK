# ARK Failure Register

This is an append-only research record. Preserve failures and supersede entries with linked follow-ups rather than silently rewriting history.

## Entry status

- **Open:** unresolved and still relevant.
- **Investigating:** reproduction or root-cause work is active.
- **Mitigated:** a change reduces the impact; regression coverage remains required.
- **Closed:** fix is verified on a recorded commit.
- **Known limitation:** documented constraint, not necessarily a defect.

## Baseline entries

### ARK-F-001 — Runtime monitor livelock risk

- **Status:** Known limitation / needs targeted regression coverage
- **Area:** Runtime evaluation / agent interaction
- **Observation:** Project documentation notes that the safety monitor can livelock a naive agent.
- **Impact:** An agent may repeatedly receive blocked or replanned actions without making progress.
- **Evidence source:** Existing README and HANDOFF caveats; this entry does not claim a fresh reproduction in this documentation change.
- **Next experiment:** Construct a deterministic minimal scenario; record transition trace, intervention count, episode length and termination reason.
- **Acceptance criterion:** The regression test either demonstrates bounded recovery or explicitly detects and reports the livelock condition.
- **Owner:** Assign in the issue/PR.

### ARK-F-002 — Threat meter is uncalibrated

- **Status:** Known limitation
- **Area:** Threat scoring
- **Observation:** Existing documentation describes the threat meter as an experimental factor index, not a calibrated risk prediction.
- **Impact:** Scores must not be presented as probabilities, forecasts, or safety certification.
- **Next experiment:** Define a labelled evaluation set, calibration protocol, baselines and uncertainty reporting before making predictive claims.
- **Acceptance criterion:** Publish calibration and out-of-distribution limitations; otherwise retain the score as a descriptive research signal.

### ARK-F-003 — External model adapter coverage is incomplete

- **Status:** Known limitation / needs verification
- **Area:** Adapters and model evaluation
- **Observation:** The generic adapter contract is not a plug-and-play catalogue of hosted providers or a fully integrated live-model benchmark runner.
- **Impact:** Local synthetic-agent results cannot be generalized to hosted frontier models.
- **Next experiment:** Add one provider adapter behind explicit opt-in, pin exact model revision, add contract tests and record cost/data handling.
- **Acceptance criterion:** A reproducible live-model run with immutable model identification and no secret values in artifacts.

## New failure entry template

Copy this block for every new failure:

```markdown
### ARK-F-XXX — Short descriptive title

- **Date (UTC):**
- **Status:** Open / Investigating / Mitigated / Closed
- **Area / module:**
- **Severity and user impact:**
- **Environment and commit SHA:**
- **Expected behaviour:**
- **Observed behaviour:**
- **Minimal reproduction / exact command:**
- **Logs, trace and artifact links:**
- **Root cause:** Confirmed / suspected / unknown (explain)
- **Fix or mitigation:**
- **Regression test:**
- **Verification result and commit:**
- **What we learned:**
- **Related issue, PR, experiment or paper:**
```

## Rules

1. Do not invent a root cause; label hypotheses as suspected.
2. Keep sensitive credentials, personal data and exploit details out of public logs.
3. Distinguish a failing test from a confirmed product defect.
4. Record failed approaches, not just the final fix.
5. Close an entry only after a regression test or documented verification passes.

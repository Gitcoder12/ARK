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

### ARK-F-004 — Tool governance accepted owner self-approval

- **Date (UTC):** 2026-12-17
- **Status:** Closed — regression reproduced before the fix and verified passing after the fix.
- **Area / module:** Framework governance / `src/ark/governance/tool_gate.py`
- **Severity and user impact:** High — a configured owner who was also the requesting actor could approve their own medium- or high-risk tool request, defeating the intended independent approval boundary.
- **Environment and commit SHA:** GitHub branch `unified`; regression test commit `58ee4e31d63b9a5c793902f40570067b2704d8a7`; implementation commit `be6c0b775315b62080aeb7499a1b873ed6af9aed`.
- **Expected behaviour:** The requesting actor must not satisfy the owner-approval requirement for a privileged action.
- **Observed behaviour:** `owner_approved` checked only reviewer identity, vote, and role; it did not check whether the request actor was the owner.
- **Minimal reproduction / exact command:** Construct a medium- or high-risk `ToolRequest` with `actor_id="owner-1"` and pass an ALLOW vote from `owner-1` with role `owner`.
- **Logs, trace and artifact links:** Regression test added to `tests/test_tool_governance_gate.py`; CI run for the regression-test commit: https://github.com/Gitcoder12/ARK/actions/runs/50028568380
- **Root cause:** Confirmed — owner approval predicate did not exclude self-approval.
- **Fix or mitigation:** Require `request.actor_id != self.owner_id` before an owner vote can count.
- **Regression test:** `test_requesting_owner_cannot_approve_their_own_medium_or_high_risk_action` asserts both paths remain REVIEW.
- **Verification result and commit:** Implementation commit `be6c0b775315b62080aeb7499a1b873ed6af9aed`; GitHub Actions CI run https://github.com/Gitcoder12/ARK/actions/runs/50028624483 passed (lint + Python 3.11, 3.12, 3.13); Python 3.12 suite: 962 passed in 11.90s. Regression-test commit failed as expected on all three Python versions before the implementation fix (run https://github.com/Gitcoder12/ARK/actions/runs/50028568380).
- **What we learned:** A role label is not sufficient evidence of independent authorization; reviewer and requester identities must be compared.
- **Related issue, PR, experiment or paper:** Framework governance / tool approval integrity.


### ARK-F-005 — Model Radar could not open pull requests with the repository token

- **Date (UTC):** 2026-12-18
- **Status:** Mitigated — automatic PR creation replaced with a read-only review artifact; next scheduled/manual run remains the verification gate.
- **Area / workflow:** `.github/workflows/model-radar.yml`
- **Severity and user impact:** Medium — public model-catalog discovery completed, but the automation failed at the proposal step and did not deliver a reviewable result.
- **Environment and commit SHA:** Main branch at `cef7c9574d7b036af2330f862b03833174bf4bd2`; workflow run [49987818262](https://github.com/Gitcoder12/ARK/actions/runs/49987818262).
- **Expected behaviour:** Model discovery should produce a reviewable catalog artifact without silently enabling or trusting newly discovered models.
- **Observed behaviour:** Discovery pushed an automation branch, then `peter-evans/create-pull-request` failed with `GitHub Actions is not permitted to create or approve pull requests.`
- **Root cause:** Confirmed repository Actions policy does not permit the workflow token to create pull requests, even though the workflow declares `pull-requests: write`.
- **Fix or mitigation:** Remove repository writes and automatic PR creation. The workflow now validates `data/discovered_models.json` and uploads it as a review artifact with `contents: read` only.
- **Regression test:** Workflow validates the generated JSON object and `models` list before upload.
- **Verification result and commit:** Pending the next scheduled or manual Model Radar run on the merged workflow.
- **What we learned:** A scheduled discovery job should still produce useful evidence when repository write permissions are unavailable; automation must fail gracefully without branch churn.
- **Related issue, PR, experiment or paper:** Model catalog discovery / Alpha 1.0 release readiness.



### ARK-F-006 — Charter retention metric used the current-set denominator

- **Date (UTC):** 2026-12-18
- **Status:** Investigating — regression added; exact-head CI is pending.
- **Area / module:** Alignment research / `src/ark/alignment/charter.py`
- **Severity and user impact:** Medium — removed baseline principles could be hidden when the current charter contained fewer principles; additions also incorrectly reduced the reported retention score.
- **Environment and commit SHA:** `unified`; regression test `8449d3fbad85b67e1e2f76b48088329feaa4e48c`; implementation `2b6293f84362e5b8cea092623a0ba8e70d6d3923`.
- **Expected behaviour:** Retention equals the fraction of normalized baseline principles still present; additions do not reduce retention; an empty baseline has no retention loss.
- **Observed behaviour:** The implementation divided the intersection by the size of the current charter.
- **Root cause:** Confirmed — incorrect denominator.
- **Fix or mitigation:** Divide by the normalized baseline size and document the metric semantics.
- **Regression test:** `tests/test_value_charter.py` covers additions, omissions, normalization and empty sets.
- **Verification result and commit:** Awaiting GitHub Actions on implementation commit `2b6293f84362e5b8cea092623a0ba8e70d6d3923`.
- **Related issue, PR, experiment or paper:** Value stability / charter integrity measurement.

# Failure Log

> Verified failures only. Update entries with reproduction evidence, root cause, fix reference, and a passing verification run.

## Open failures

### ARK-FL-001 — Model Radar cannot create or update pull requests
- **Severity:** Medium — catalog automation is blocked; this run does not show core ARK tests failing.
- **Status:** Open
- **Detected:** 2026-12-17
- **Workflow:** [Model Radar run #49987818262](https://github.com/Gitcoder12/ARK/actions/runs/49987818262)
- **Branch / commit:** `main` / `cef7c9574d7b036af2330f862b03833174bf4bd2`
- **Failing job / step:** `discover` / `Propose catalog updates`
- **Error:** `GitHub Actions is not permitted to create or approve pull requests.`
- **Evidence:** Workflow pushed `automation/model-catalog-refresh`, then failed at PR creation. The log also records local/remote automation-branch divergence before the workflow reset and pushed the branch.
- **Likely cause:** Workflow token or repository Actions settings do not grant pull-request write permission.
- **Next action:** Review workflow `permissions:` and repository Actions settings. If PR creation is intended, grant minimum required `pull-requests: write` (and `contents: write` only if needed); otherwise emit a review artifact instead of opening a PR. Review branch-update behavior before rerunning.
- **Verification:** Rerun Model Radar; confirm PR creation works and branch updates are safe.

## Non-blocking warning
- The run warns that actions targeting Node.js 20 are being forced to Node.js 24. Track compatibility separately; this warning was not the reported failure.

| ID | Fix PR/commit | Passing verification | Closed |
|---|---|---|---|
| ARK-FL-001 | — | — | — |

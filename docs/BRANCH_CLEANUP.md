# ARK — Branch Safety and Cleanup Record

**Audit date:** 2026-12-14  
**Default branch:** main  
**Release branch:** release/alpha-1.0

## Current pull-request state

The only open pull request at this audit is PR #76, the Alpha 1.0 release-preparation branch. All other work previously open in the stabilization queue has been merged or closed. Recheck GitHub before any later cleanup.

## Branch safety policy

- Preserve main and release/alpha-1.0.
- Preserve every branch associated with an open pull request.
- Do not delete a branch merely because its PR is merged or closed.
- Before pruning, compare the branch with main, inspect unique commits, and verify that no open PR uses it as a base.
- Never force-push shared history as part of cleanup.
- Record the final SHA, associated PR, and reason before deleting a branch reference.

## Recent stabilization work

The release branch now includes the latest mainline work for architecture documentation, experiment input contracts, hosted-agent JSON/truncation handling, and safety regression coverage. The release branch also carries explicit recovery metrics and the Alpha release documentation.

## Cleanup performed

No remote branch deletion or force-push was performed during this audit. This document is a safety record, not a claim that every historical branch has been proven disposable.

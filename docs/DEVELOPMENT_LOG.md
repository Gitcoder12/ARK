# ARK — Development Calendar and Project Chronicle

**Reconstructed:** 2026-12-12 | **Date basis:** GitHub UTC timestamps

> **Completeness:** This is an evidence-backed reconstruction from GitHub commit and PR history. It cannot recover work done in other AI-model chats, local uncommitted changes, deleted/unpushed branches, or private sessions. Missing dates do not prove that no work happened.

## Repository history

GitHub mainline retrieval: **413 commits**, 2026-09-15 through 2026-12-07. Closed-PR retrieval: **53 merged PRs**, 2026-11-16 through 2026-12-08. Commit counts and merged PR counts are different measures.

| Date (UTC) | Verified milestone |
|---|---|
| 2026-09-15 | Initial Python package skeleton, project configuration, gitignore, and ARK research plan. |
| 2026-09-29 | Follow-up file upload recorded. |
| 2026-10-08 | v0.5.0 integration milestone: merged lines, audit fixes, and stressors. |
| 2026-11-01 | Identity/charter tests and alignment-module initialization. |
| 2026-11-13 to 14 | Logic-core drift signature, agent/environment isolation, audit documentation, citation alignment, and supporting tests. |
| 2026-11-16 | Major merge wave: learned baseline/adversarial probes (#18), audit/data-integrity work (#21), first status snapshot (#22), alignment self-regulation gate (#23), citation/handbook work (#25–26), strict input validation (#27). |
| 2026-11-17 | Power leases (#31), human/team ownership handoffs (#32), existential-risk observatory (#33–35), army/squad safeguards (#29–30). |
| 2026-11-18 | Omelas safeguards (#37, #39), coexistence harmonizer (#40), ROBOPIA (#41), ARKWorld hub (#42), examples documentation (#43). |
| 2026-11-19 | Research library/live feed (#44), ARK Research Priority Index (#45), repository comparison (#46). |
| 2026-11-20 | Constitution enforcement at action gate (#48) and honest status snapshot (#53). |
| 2026-11-21 to 22 | Lighthouse (#54), system-health preflight (#60), ARKCheck/Magnifier specifications (#65–66), evaluation CLI (#69), branch and command guides (#64, #67, #70). |
| 2026-11-25 | Robotics safety supervision (#68), blocked-action recovery (#71), bounded selfhood research (#73), Resources intelligence (#63). |
| 2026-11-27 | Researcher risk observatory (#75), hosted-model GridWorld lab/usage meter (#78). |
| 2026-11-28 | Models Box, Agents Box, and mission module (#81). |
| 2026-12-01 | Alpha/version history clarity (#91), auditable recovery metrics and experiment traces (#92). |
| 2026-12-03 | Cognition-ledger hardening and benchmark-score isolation (#101). |
| 2026-12-07 | Performance-first model routing (#108), hosted OpenAI-compatible endpoints (#109), evidence-gated learning (#111), scheduled model discovery (#113), Rust simulation groundwork. |
| 2026-12-08 | GEB foundation CI lint fixes (#121). |
| 2026-12-12 | Current Phase 1 changes are on existing PR #125, hyper-stress-lab. The limiter changes are not merged yet. |

## 2026-12-12 — Phase 1 work log

### Existing PR #125 — Hyper Stress Lab

- Added explicit privilege capability sets in src/ark/limiters/gates.py: ZERO has no capabilities; MINIMAL has STAY; STANDARD has STAY/MOVE/OBSERVE/REPORT; FULL adds MODIFY/SPAWN/ACQUIRE.
- Added a named-capability gate while preserving the integer GridWorld action API. GridWorld currently exposes only UP, DOWN, LEFT, RIGHT, STAY. MODIFY/SPAWN/ACQUIRE are capability categories for future adapters, not current GridWorld operations.
- Integrated optional keyword-only limiter into run_episode(). Proposed actions are checked before the monitor; monitor replan/recovery replacements are checked again before the environment step.
- Added tests for all four privilege tiers, runtime enforcement, and monitor-replan bypass.
- Commits: f91e33c, e7fa4b3, 84c90dd, 6d018b3, 43bdd41, 4b38082.
- Run #48948864164 initially exposed a missing Decision import in the new monitor-replan test; fixed in commit 4b38082. Final CI run #48949164968 passed on the development-log-inclusive branch head a343ec0: lint and all test jobs passed, with 433 tests passing in the inspected Python 3.11 and default test jobs.
- PR status at log creation: open draft; not merged; no release tag.

## Daily entry template

### YYYY-MM-DD — ARK session

- Goal:
- Files changed and rationale:
- Tests added/changed:
- Commit SHA(s):
- PR and URL:
- CI run and result:
- Remaining limitations:
- Source (GitHub URL or exported session):

## History recovery backlog

- Add relevant exports from other AI models to recover decisions and work not reflected in GitHub.
- Add work from local-only or deleted/unpushed branches when source material is available.
- Record experiment command, commit SHA, seed, configuration, and retained output.
- Mark work complete only when code, tests, and CI evidence support the claim.

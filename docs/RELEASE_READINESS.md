# ARK Alpha 1.0 — Release Readiness

**Working branch:** release/alpha-1.0  
**Package version:** 0.6.0  
**Status:** stabilization in progress; not a release candidate or published 1.0.0.

## Release policy

This branch is limited to stabilization, correctness, regression tests, documentation, CI, reproducibility, and release evidence. Do not expand the product scope during this cycle.

ARK is a synthetic GridWorld research framework. Its rule-based monitor is not an OS sandbox, physical safety controller, model certification, or real-world alignment guarantee. Hosted-model support is an explicit experiment adapter, not production routing.

## Latest completed CI evidence

- Commit: fd54eec27f4615a9fa18426ac1a70352fe63869c
- Workflow run: 49348002589 — success.
- Jobs: Ruff lint and full pytest on Python 3.11, 3.12, and 3.13.
- This run did not execute the manual zero-budget-smoke workflow, live Ollama inference, live OpenRouter inference, research-feed automation, or every Streamlit page.
- Subsequent documentation and workflow changes require a fresh exact-commit run before this evidence can be treated as final.

## Acceptance gates

- [x] Ruff and full pytest matrix passed on the recorded commit.
- [x] Experiment input contracts and fail-closed safety regressions are included in the branch.
- [x] Recovery activation, recovery steps, recovery success, and per-step trace are explicit metrics; recovery association is not presented as proof of causation.
- [ ] Fresh external install and basic workflow completed by a developer unfamiliar with the repository.
- [ ] Live Ollama evaluation recorded on a machine with Ollama and a selected model installed.
- [ ] Offline zero-budget smoke workflow executed on the final release commit.
- [ ] Optional hosted OpenRouter smoke explicitly enabled and recorded; no live hosted run is assumed from mocked tests.
- [ ] Research-feed workflow validates generated data and opens/updates a PR on manual and scheduled runs.
- [ ] Individual dashboard pages and research modules receive broader smoke coverage.
- [ ] README, package metadata, changelog, and release notes agree on the intended release identity.
- [ ] Final release is tagged only after all gates are evidenced on the exact release commit.

## Interpretation rules

- Small deterministic smoke runs validate execution and report shape; they are not statistically conclusive benchmarks.
- CI verifies covered software paths only.
- Hosted provider availability, pricing, and rate limits can change.
- No speedup, safety percentage, or real-world transfer claim is allowed without a reproducible measurement.

## Release stop line

Do not publish or tag Alpha 1.0 while any required gate remains open. Keep package version 0.6.0 until release approval and metadata updates are deliberate.

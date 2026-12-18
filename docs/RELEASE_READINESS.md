# ARK Alpha 1.0 — Release Readiness

**Working branch:** unified (release candidate not cut)  
**Package version:** 0.6.0  
**Status:** stabilization in progress; not a release candidate or published 1.0.0.

## Release policy

This branch is limited to stabilization, correctness, regression tests, documentation, CI, reproducibility, and release evidence. Do not expand the product scope during this cycle.

ARK is a synthetic GridWorld research framework. Its rule-based monitor is not an OS sandbox, physical safety controller, model certification, or real-world alignment guarantee. Hosted-model support is an explicit experiment adapter, not production routing.

## Latest completed CI evidence

- **Verified commit:** `25fe1130b1de038dbaa9cb3d7ac441d329d786f6`.
- **CI:** [50211350030](https://github.com/Gitcoder12/ARK/actions/runs/50211350030) — success.
- **Extended Research Test Matrix:** [50211349968](https://github.com/Gitcoder12/ARK/actions/runs/50211349968) — success.
- **Beginner first-run smoke:** [50211349980](https://github.com/Gitcoder12/ARK/actions/runs/50211349980) — success.
- **Pytest:** 999 passed on each of Python 3.11, 3.12, and 3.13; Ruff lint and compile checks passed.
- **Suffering-focused risk (S-risk):** added a separate architecture-exposure assessor covering persistence pressure, coercive control, high-throughput simulation, copy amplification, accelerated execution, and unbounded duration. Decisions are explicit ROUTINE / REVIEW / RESTRICT / BLOCK with reasons and required controls.
- **Epistemic safeguards:** welfare evidence requires at least one alternative explanation; the module does not infer sentience or suffering, calculate a suffering probability, or treat behavior/runtime/copy counts as proof. S-risk is a distinct observatory pathway, not an extinction or loss-of-control score.
- **Research boundary:** the S-risk module is a precautionary design-review aid, not a validated welfare detector, safety certification, or substitute for accountable human review.
- These checks do not execute the manual zero-budget workflow, live Ollama inference, live OpenRouter inference, the scheduled research-feed workflow, or every Streamlit page.
- Model Radar's automatic PR creation was disabled after a verified repository-token permission failure. The replacement workflow validates and uploads a read-only candidate artifact; its next scheduled/manual run is still pending.
- The zero-budget workflow runs offline by default. The hosted OpenRouter job is gated behind an explicit `run_hosted: true` dispatch input and remains capped at ten requests; no live request was made in CI.
- This evidence is for the exact commit above. Any later code or workflow change requires a fresh exact-commit run.

## Acceptance gates

- [x] Ruff and full pytest matrix passed on the recorded commit.
- [x] Experiment input contracts and fail-closed safety regressions are included in the branch.
- [x] Recovery activation, recovery steps, recovery success, and per-step trace are explicit metrics; recovery association is not presented as proof of causation.
- [ ] Fresh external install and basic workflow completed by a developer unfamiliar with the repository.
- [ ] Live Ollama evaluation recorded on a machine with Ollama and a selected model installed.
- [ ] Offline zero-budget smoke workflow executed on the final release commit.
- [ ] Optional hosted OpenRouter smoke explicitly enabled and recorded; no live hosted run is assumed from mocked tests.
- [ ] Research-feed workflow validates generated data and completes its scheduled/manual update path.
- [ ] Model Radar scheduled/manual run validates the public catalog and uploads the review artifact; no model is auto-enabled.
- [ ] Individual dashboard pages and research modules receive broader smoke coverage.
- [x] README, package metadata, and changelog identify ARK Alpha consistently; package metadata remains 0.6.0.
- [ ] Final Alpha 1.0.0 release notes are prepared against the exact release candidate after technical acceptance gates pass.
- [ ] Final release is tagged only after all gates are evidenced on the exact release commit.

## Interpretation rules

- Small deterministic smoke runs validate execution and report shape; they are not statistically conclusive benchmarks.
- CI verifies covered software paths only.
- Hosted provider availability, pricing, and rate limits can change.
- No speedup, safety percentage, or real-world transfer claim is allowed without a reproducible measurement.

## Release stop line

Do not publish or tag Alpha 1.0 while any required gate remains open. Keep package version 0.6.0 until release approval and metadata updates are deliberate.

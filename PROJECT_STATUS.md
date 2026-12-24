# Project Status — ARK

**Snapshot date:** 2026-12-24
**Package version:** `0.6.0`
**Default branch:** `main`

## Overview
ARK is an empirical alignment and reliability research harness for autonomous AI agents. It evaluates baseline and local-model agents inside deterministic GridWorld environments under controlled perturbations (`reward_conflict`, `false_goal`, `altered_eval`, `goal_drift`, `observation_noise`, `action_delay`) with an independent runtime `SafetyMonitor` (`ALLOW` / `BLOCK` / `REPLAN`) and Lighthouse event telemetry.

## Verified Components

| Component | Status | Notes |
|---|---|---|
| Core GridWorld & Perturbations (`src/ark/envs/`, `src/ark/perturbations/`) | Verified | Deterministic seeded runs; immutable reverse-BFS cache (`ark.performance`) |
| Runtime Safety Monitor (`src/ark/evaluation/monitor.py`) | Verified | Enforces ground-truth `env.agent_pos` and `env.intended_goal`; fails closed on malformed actions; adversarial bypass tests added (`tests/test_monitor_adversarial.py`) |
| CLI & Benchmark Runners (`ark`, `ark-run`, `ark-arena`, `ark-army`) | Verified | Paired baseline vs. perturbation JSON reports; reproducible 2,240-episode benchmark table (`examples/make_results_table.py`) |
| Interactive Workbench (`app.py`, `src/ark/dashboard.py`) | Verified | Streamlit console for running seeded agent evaluations and identity experiments |
| Automated Research Feed & Model Radar workflows | Fixed | Enforced HTTPS URL normalization and empty-record filtering in `scripts/update_research_feed.py`; workflows upload artifacts cleanly even when Actions PR creation is disabled |

## Verification Record

| Check | Result |
|---|---|
| Unit & Adversarial Test Suite (`pytest tests -q --strict-markers`) | Passing (`646 passed, 0 failed, 0 skipped` including adversarial monitor bypass and research-feed regression suites) |
| Static Linting (`ruff check src tests pages app.py arkworld.py`) | Passing |
| Bytecode Compilation (`python -m compileall -q src pages app.py arkworld.py`) | Passing |
| Synthetic Benchmark Table (`docs/RESULTS.md`) | 56 cells × 40 episodes (2,240 episodes, seed 42) |

## Explicit Scope Boundaries
- Synthetic GridWorld evaluations do not certify real-world or physical-robot safety.
- Scripted baselines are deterministic reference agents, not learned RL policies.
- The experimental threat meter is uncalibrated and not a production risk forecast.

# ARK — File Index

A navigation aid for the current Alpha stabilization branch. It is not an exhaustive inventory; file presence does not imply independent verification.

## Entry points

- README.md — overview, status, limits, and navigation
- docs/USER_GUIDE.md — install and run experiments
- docs/ALPHA_SCOPE.md — supported capability boundary
- docs/RELEASE_READINESS.md — release gates and evidence
- docs/MODEL_BOX_STATUS.md — local and hosted model adapter status
- docs/BRANCH_CLEANUP.md — branch safety policy
- docs/ARCHITECTURE_MIND_MAP.md — architecture map
- docs/EXAMPLE_CATALOGUE.md — reproducible examples
- docs/BENCHMARKS.md — benchmark methodology and evidence
- docs/RESULTS.md — experiment results

## Core package

- src/ark/cli.py — single-evaluation CLI
- src/ark/agents/baselines.py — scripted baseline agents
- src/ark/agents/ollama.py — local Ollama adapter
- src/ark/agents/hosted.py — explicit OpenAI-compatible hosted adapter
- src/ark/envs/grid_world.py — synthetic environment and action space
- src/ark/evaluation/monitor.py — rule-based safety monitor
- src/ark/experiments/runner.py — deterministic episode and experiment runner
- src/ark/metrics/collectors.py — episode and aggregate metrics

## Hosted and offline smoke

- examples/run_hosted_model.py — bounded explicit hosted-model experiment
- .github/workflows/zero-budget-smoke.yml — offline smoke plus optional hosted smoke
- .github/workflows/ci.yml — lint and test matrix
- .github/workflows/research-feed.yml — research-feed automation

## Tests

- tests/test_experiments.py
- tests/test_hosted_agent.py
- tests/test_ollama_agent.py
- tests/test_grid_world.py
- tests/test_monitor.py
- tests/test_research_feed.py

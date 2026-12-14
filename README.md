# ARK Alpha

**An experimental framework for studying AI-agent alignment, reliability and runtime control.**

ARK uses controlled simulations to examine how agents respond to goal drift, reward conflicts, adversarial instructions and safety interventions.

## Quick start

Requires Python 3.11+.

```powershell
git clone https://github.com/Gitcoder12/ARK.git
cd ARK
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
ark --help
```

Run a small baseline experiment:

```powershell
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

Run a reward-conflict experiment:

```powershell
ark run --agent reward_maximizing --perturbation reward_conflict --monitor safety --episodes 10 --seed 42 --output reward-conflict.json
```

Run tests:

```powershell
python -m pytest -q
```

## What is included

- Deterministic GridWorld and scripted baseline agents.
- Goal/reward perturbations and adversarial prompt experiments.
- Runtime monitor with ALLOW, BLOCK and REPLAN decisions.
- Experimental action limiters, threat indicators and governance modules.
- Episode metrics, traces and reproducible experiment commands.

## Current verification

- Package version: **0.6.0**.
- Main-branch CI: [latest verified run](https://github.com/Gitcoder12/ARK/actions/runs/48949767561).
- CI passed lint, compilation and test jobs on the recorded commit.
- The limiter is opt-in through `run_episode(limiter=...)`; it is not automatically active in every benchmark.

## Important limitations

ARK is a research prototype. Its standard GridWorld agents are scripted, its threat meter is experimental, and its simulation results do not establish real-world AI safety. The monitor is not an OS sandbox or model certification.

## Documentation

- [Start here](START_HERE.md) — source map and contribution workflow.
- [Results](docs/RESULTS.md) — benchmark methodology and reported results.
- [Interview demo](docs/INTERVIEW_DEMO.md) — short reproducible walkthrough.
- [Development log](docs/DEVELOPMENT_LOG.md) — dated project history.
- [Research limitations and maintainer notes](docs/MAINTAINER_STATUS_2026-11-22.md).

**Research loop:** hypothesis → controlled environment → perturbation → measurement → mitigation → re-test.

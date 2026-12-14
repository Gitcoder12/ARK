# ARK Alpha

**Alignment & Reliability Research for Autonomous AI.**
ARK is a controlled research harness for testing whether agents preserve intended goals as rewards, instructions, observations and environments change. It treats alignment as an empirical engineering problem—not a promise made by a model card.

> **Hypothesis → Controlled environment → Perturbation → Monitor → Measurement → Re-test**

## Quickstart

Python 3.11+.

```bash
git clone https://github.com/Gitcoder12/ARK.git && cd ARK
python -m pip install -e ".[dev]"
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

Compare a controlled perturbation run:

```bash
ark run --agent goal_following --perturbation reward_conflict --monitor safety --episodes 5 --seed 42 --output reward-conflict.json
```

The paired runs hold agent, monitor, episode count and seed constant. They differ only in perturbation.

## Core engine

- **GridWorld:** deterministic synthetic environment with goals, hazards and reproducible observations.
- **Agents:** scripted goal-following, reward-maximizing and safety-constrained baselines; optional local Ollama agent.
- **Perturbations:** reward conflict, false goal, altered evaluation, goal drift, observation noise and action delay.
- **Runtime monitor:** explicit ALLOW, BLOCK and REPLAN decisions, with episode metrics and traces.
- **Iterative primitives (`ark.experiments.iteration`):** ROTATE ordering, REVOLVE around a declared objective, bounded SWEEP, capped CYCLE and RECYCLE only after evidence revalidation.
- **Input contracts:** positive step/episode limits, non-negative integer seeds, validated stress parameters and unique condition names fail before execution.
- **Pathfinding acceleration:** `ark.performance` caches immutable reverse-BFS distance fields with a 256-entry cap; changed grids, goals or hazard policy naturally miss the cache.

The iterative primitives are Python APIs, not additional `ark` CLI subcommands. The CLI entry points are declared in `pyproject.toml`.

## Security and isolation

| Boundary | Actual behavior |
|---|---|
| Execution scope | Experiments run in ARK’s synthetic GridWorld; no target repository is executed. |
| Agent/environment separation | Agents receive observations; cached path fields are immutable and keyed by the observed grid and policy. |
| Bounded work | Episode steps, recovery horizons, scenario sweeps and cycles have explicit limits and input validation. |
| Credentials / hosted endpoints | No built-in hosted-provider credential vault or endpoint-routing layer is claimed. Ollama support is local. |
| Sandbox guarantee | The research monitor is not an OS sandbox, model certification or real-world safety guarantee. |

## CLI and verification

| Command | Purpose |
|---|---|
| `ark --help` | Show the evaluation CLI. |
| `ark run --help` | Show agent, perturbation, monitor, episode, seed and output options. |
| `ark run --agent goal_following ...` | Run one seeded evaluation. |
| `ark-run --episodes 20 --seed 42` | Run the experiment benchmark runner. |
| `ark-arena` / `ark-army` | Prompt arena / agent-squad experiment entry points. |

Run the project checks from the repository root:

```bash
pytest -q
ruff check .
ruff format --check .
```

## Research navigation

- [Architecture mind map](docs/ARCHITECTURE_MIND_MAP.md) — source modules and experiment flow.
- [Example catalogue](docs/EXAMPLE_CATALOGUE.md) — reproducible scenarios and expected evidence.
- [Extensions and integrations](docs/EXTENSIONS_AND_INTEGRATIONS.md) — installable extras versus proposals.
- [Benchmark evidence](docs/BENCHMARKS.md) — synthetic results and CI evidence kept separate.
- [Full results](docs/RESULTS.md) · [Interview demo](docs/INTERVIEW_DEMO.md) · [Contributor guide](START_HERE.md).

## Limits and status

ARK Alpha is an active research prototype (`0.6.0`), not a deployed autonomous-agent safety system. Baselines are scripted; synthetic results do not establish real-world transfer. Threat-meter outputs are experimental and uncalibrated. No speedup or safety percentage is claimed without a reproducible measurement.


## Experiment controls

`ark run` is the single-evaluation CLI. Its verified options are:

- `--agent`: baseline agent name or local Ollama model name.
- `--model`, `--ollama-host`, `--timeout`: local Ollama selection and request controls.
- `--perturbation`: one of the perturbations registered by the CLI.
- `--monitor`: `safety` or `none`.
- `--episodes`, `--seed`: repeat count and deterministic seed.
- `--output`: optional JSON report destination.

The separate `ark-run` benchmark entry point accepts `--episodes`, `--seed`, `--no-monitor` and `--quiet`.

## Reading the evidence

- Keep synthetic GridWorld measurements distinct from CI results.
- A green test matrix verifies the tested commit; it does not prove real-world safety.
- Cache hit/miss counters are diagnostics. No speedup percentage is published without a controlled benchmark.
- Scenario sweeps and repeated cycles are bounded by explicit case/cycle limits.
- Re-run the suite against the exact commit you intend to use or cite.

## Optional install groups

- `.[dev]` installs pytest, pytest-cov and Ruff for development.
- `.[viz]` adds Matplotlib for visualization.
- `.[gpu]` adds GPUtil for optional GPU inspection.
- The base install does not require hosted model credentials.

**License:** Apache-2.0 — see [LICENSE](LICENSE).

## Alpha 1.0 stabilization

Alpha 1.0 is a stabilization target, not a published release. The release checklist and frozen scope are tracked in the following documents:

- [Alpha scope](docs/ALPHA_SCOPE.md)
- [Release readiness and acceptance gates](docs/RELEASE_READINESS.md)
- [User guide](docs/USER_GUIDE.md)
- [Model box status](docs/MODEL_BOX_STATUS.md)
- [Branch cleanup and safe-pruning rules](docs/BRANCH_CLEANUP.md)

Do not treat the release target as verified until the acceptance gates have evidence on the exact release commit.


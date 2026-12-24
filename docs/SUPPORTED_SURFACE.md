# Supported Surface — ARK

**Branch assessed:** `unified`  
**Package version in project metadata:** `0.6.0`  
**Purpose:** Empirical research on agent behaviour and reliability under controlled perturbations.

This document describes the repository's implemented and documented surface. It is not a release certification. A declared entry point or existing module is not, by itself, proof that every workflow has been independently exercised.

## Canonical code and primary workflow

- New installable Python package code belongs under `src/ark/`.
- The primary evaluation path is the synthetic GridWorld, agent, perturbation, runtime monitor, experiment runner, and metrics pipeline.
- Install development dependencies with `python -m pip install -e ".[dev]"`.
- The primary CLI is registered as `ark`; the experiment runner is also registered as `ark-run`.
- The operational instructions and examples are in [USER_GUIDE.md](USER_GUIDE.md). The capability boundary is also described in [ALPHA_SCOPE.md](ALPHA_SCOPE.md).

## Implemented research components

| Area | Implemented surface | Boundary |
|---|---|---|
| Environment | Seeded synthetic discrete GridWorld | Not a physical or photorealistic simulator |
| Agents | Scripted baseline agents and selected local/hosted model adapters | Scripted baselines are not learned general agents |
| Perturbations | Controlled goal, reward, observation, evaluation, and action perturbations | Synthetic stressors; not an exhaustive threat model |
| Runtime monitor | Rule-based ALLOW / BLOCK / REPLAN decisions and bounded recovery | Not an OS sandbox or proof of alignment |
| Metrics | Episode outcomes, hazards, interventions, recovery and traces | Metrics describe this benchmark only |
| Local inference | Ollama adapter | Requires a reachable local Ollama service and installed model |
| Hosted inference | Explicit provider/model selection through documented adapters and examples | Live provider behaviour requires credentials and separate live validation; no mocked CI result proves live quality |
| Research UI | Streamlit ARKWorld hub and research pages | Not a drag-and-drop multi-agent editor |

## Registered command-line entry points

The project metadata registers `ark`, `ark-scan-models`, `ark-run`, `ark-arena`, `ark-army`, `ark-risk`, `ark-omelas`, `ark-harmony`, `ark-world`, and `ark-robopia`.

These are packaging entry-point declarations, not a claim that every specialized command has been independently smoke-tested on every platform. Use each command's help output and its specific documentation before relying on it.

## Verification

- Run the test suite with `python -m pytest -q`.
- Run lint with `ruff check src tests`.
- Check formatting with `ruff format --check src tests`.
- Run the documented CLI and live-model smoke checks separately; live inference is not established by mocked tests.
- Record the exact commit, Python version, seed, configuration, command, and retained output for research results.

No test result is asserted by this document. Check the current CI runs for the exact `unified` head before treating a workflow as verified.

## Explicit non-claims

ARK does not claim universal alignment, model certification, production safety enforcement, physical-robot control, simulator-to-hardware transfer, or a monitor that cannot be bypassed or livelocked. See [ALPHA_SCOPE.md](ALPHA_SCOPE.md) for the current stop line.

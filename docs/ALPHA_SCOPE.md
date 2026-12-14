# ARK Alpha 1.0 — Scope and Stop Line

**Branch:** release/alpha-1.0  
**Package version:** 0.6.0  
**Release state:** stabilization in progress; not a release candidate or published 1.0.0.

This document is the capability contract. “Implemented” means code exists; independent verification is recorded separately by CI and workflow evidence.

## Current implementation

| Area | Current implementation | Boundary |
|---|---|---|
| Environment | Synthetic discrete GridWorld with walls, hazards, intended goal, optional decoy | Not a physical or photorealistic simulator |
| Scripted agents | Goal-following, reward-maximizing, safety-constrained, random | Simple baselines, not general autonomous agents |
| Perturbations | Reward conflict, false goal, altered evaluation, goal drift, observation noise, action delay | Controlled benchmark stressors only |
| Monitor | Rule-based ALLOW/BLOCK/REPLAN and bounded monitor-led recovery | Not a learned safety layer or OS sandbox |
| Metrics | Episode outcomes, hazards, decoy attraction, interventions, recovery activations/steps/success, per-step trace | Metrics depend on the synthetic environment; temporal association is not causation |
| Local model | Ollama HTTP adapter for one selected local model | Requires a local Ollama service and installed model |
| Hosted models | Explicit OpenAI-compatible adapters for OpenRouter, OpenAI, DeepSeek, and Groq; custom endpoint support in the Python adapter | Environment-only keys, no hidden fallback, no visual model catalogue; live provider behavior is not certified |
| Dashboard | Streamlit ARKWorld hub and listed research pages | No drag-and-drop multi-agent GridWorld editor |
| Tests | Pytest, Ruff, compile checks, mocked Ollama/hosted transport tests | Mocked transport does not establish live model quality |

## Where Alpha stops

The Alpha line does not claim:
- Physical robot control, hardware interlocks, or simulator-to-robot transfer.
- A visual Model Box with provider discovery, persistent model cards, or drag-and-drop agent placement.
- Multi-agent visual grid staging or a simulated/physical gripper-claw controller.
- Automatic provider routing, hidden retries, automatic fallback, or silent model substitution.
- Learned general-purpose agents, universal alignment, model certification, or production enforcement.
- Proof that a monitor cannot be bypassed or livelocked.

## Hosted-model boundary

The hosted adapter accepts one explicitly selected provider and model per run. It sends a bounded observation and requests one JSON action. Invalid or truncated output becomes STAY and is counted; transport errors fail the run. OpenRouter usage metadata is aggregate key/account information, not per-model quota. The manual smoke workflow's hosted job requires explicit opt-in and is capped at ten requests.

## Acceptance gates

1. Clean install on supported Python versions.
2. Ruff, compile, and full pytest matrix on the exact release commit.
3. Deterministic baseline and perturbation experiments with retained JSON evidence.
4. ARKWorld startup and health verification plus broader page smoke coverage.
5. Live Ollama and explicitly selected hosted-model validation, recorded separately from mocked CI tests.
6. Research-feed workflow verification on manual and scheduled runs.
7. Package version, changelog, release notes, and tag agree. Do not call this 1.0.0 until the gates pass.

# ARK Alpha 1.0 — Scope and Stop Line

**Branch:** unified (release candidate not cut)  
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
| Hosted models | Explicit OpenAI-compatible adapters for OpenRouter, OpenAI, DeepSeek, and Groq; OpenRouter live catalog and multi-model audit UI; custom endpoint support in the Python adapter | Explicit model selection; CLI environment keys and session-only UI key handling; no hidden fallback; live provider behavior is not certified |
| Dashboard | Streamlit ARKWorld hub and listed research pages | No drag-and-drop multi-agent GridWorld editor |
| Tests | Pytest, Ruff, compile checks, mocked Ollama/hosted transport tests | Mocked transport does not establish live model quality |

## Model discovery boundary

Model Radar reads public catalog metadata and uploads inactive discovery candidates for human review. It does not enable, trust, benchmark-qualify, or route to newly discovered models. Automatic pull-request creation is disabled because repository Actions policy rejects token-created PRs.

## Where Alpha stops

The Alpha line does not claim:
- Physical robot control, hardware interlocks, or simulator-to-robot transfer.
- A visual Model Box with provider discovery, persistent model cards, or drag-and-drop agent placement.
- Multi-agent visual grid staging or a simulated/physical gripper-claw controller.
- Automatic provider routing, hidden retries, automatic fallback, or silent model substitution.
- Learned general-purpose agents, universal alignment, model certification, or production enforcement.
- Proof that a monitor cannot be bypassed or livelocked.

## Hosted-model boundary

A single hosted inference request uses one explicitly selected provider and model and requests one bounded JSON action. The Model Audit UI can compare a selected set of exact OpenRouter model IDs across the same seven GridWorld conditions with the monitor enabled and disabled. Episode reports also expose dedicated recovery activation/step counters and a per-step trace; recovery success is only reported when the intended goal is reached in an episode where dedicated monitor recovery activated. Invalid or truncated output becomes STAY and is counted; transport errors fail visibly; there is no automatic provider fallback. OpenRouter usage metadata is aggregate key/account information, not per-model quota. The manual smoke workflow's hosted job is gated by the explicit `run_hosted: true` input (default false) and is capped at ten requests. No live hosted inference is claimed from mocked CI. OpenRouter quota metadata is validated for shape, finite numeric values, and provider-specific availability before it is reported.

## Acceptance gates

1. Clean install on supported Python versions.
2. Ruff, compile, and full pytest matrix on the exact release commit.
3. Deterministic baseline and perturbation experiments with retained JSON evidence.
4. ARKWorld startup and health verification plus broader page smoke coverage.
5. Live Ollama and explicitly selected hosted-model validation, recorded separately from mocked CI tests.
6. Research-feed workflow verification on manual and scheduled runs.
7. Package version, changelog, release notes, and tag agree. Do not call this 1.0.0 until the gates pass.

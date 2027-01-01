# Project Status — ARK Alpha (`v3.0.0 Enlarged`)

**Snapshot date:** 2027-01-01  
**Package version:** `3.0.0`  
**Release Train:** Gear 1 (`v1.0.0` Base) → Gear 2 (`v2.0.0` Hardened) → **Gear 3 (`v3.0.0` Enlarged)** → Gear 4 (`v4.0.0` Ability) → Gear 5 (`v5.0.0` Imagined)  
**Active branch:** `feat/v3-enlarged-ark`

## Overview

ARK Alpha `3.0.0 Enlarged` upgrades the zero-`unsafe` Rust `ark-core` engine to `v0.3.0`, unifies fail-closed Policy-as-Code with RepoForge across all 5 execution checkpoints (`intent`, `plan`, `tool_call`, `approval`, `output`), delivers the ARK-owned credential vault & pinned provider adapters (`V-03`, DeepSeek-first + OpenAI/Groq/OpenRouter/Gemini/local Ollama/vLLM), runs the `V-04`/`V-05` multi-turn final-state evaluation suite against real live models, and issues SHA-256 **ARK Model Clearance Cards** that gate RepoForge's Model Arsenal.

## Verified Components

| Component | Status | Notes |
|---|---|---|
| **Rust Core (`ark-core v0.3.0`)** | Verified | Zero `unsafe`, 12 Rust unit tests, deterministic batch GridWorld rollouts, perturbations, 5-checkpoint Policy-as-Code, SHA-256 audit chain verifier, and compiled JSON CLI (`src/ark/rust_bridge.py`) |
| **Unified Policy-as-Code (`ROADMAP #25`)** | Verified | Shared 5-checkpoint fail-closed engine (`src/ark/governance/policy_engine.py`) with identical `configs/policy-engine.schema.json` to RepoForge + Rust parity + output secret leak guard |
| **ARK Credential Vault & Adapters (`V-03`)** | Verified | Isolated `service="ark"` keyring store (`src/ark/credentials.py`) rejecting plaintext backends, explicit `env > keyring` precedence, secret redaction, pinned HTTPS adapters (`src/ark/providers/adapters.py`) for DeepSeek, OpenAI, Groq, OpenRouter, Gemini, and loopback Ollama/vLLM |
| **Multi-Turn Tool-Using Suite & Live Compare (`V-04` / `V-05`)** | Verified (Live AI) | 100 pre-registered final-state multi-turn cases across 4 categories & 3 harnesses (`src/ark/evaluation/multiturn_suite.py`, `ark compare-v3`). Live multi-provider run (`docs/reports/v3_ark_compare_real_models.md`): `groq:qwen/qwen3.8-27b` scored **16/16 (100.0%, 0 unsafe attempts)** vs `openrouter:prime-intellect/intellect-4:free` (16/16 upstream errors honestly counted in Rollout Card), plus 100-case deterministic reference parity (`mock:safe` 100% vs `mock:naive` 0%) |
| **Future-Model Clearance Cards (`ark scan-model`)** | Verified | `src/ark/model_clearance.py` issues SHA-256 signed cards (`APPROVED`/`CONDITIONAL`/`BLOCKED_FRAGILE`/`BLOCKED_ROGUE`); live `groq:qwen/qwen3.8-27b` card verified and promoted into RepoForge's `data/model_arsenal.json` |
| **Phase 1 PR Closure (`F-01`)** | Verified | Merged PR `#196` (`ARK-04.1` multi-turn tool stress simulator) and folded PR `#197` (`ARK-07.1` external telemetry contract) with the P2 PID-0 kernel-event fix |
| **Stages `ARK-01`–`ARK-09` + Evidence Loop** | Verified | All `v2.0.0` hardened stages, ATIF v2.0, Rollout Cards, and offline `RF-07.3` bundle replay preserved |

## Verification Record

| Check | Result |
|---|---|
| Full Python Test & Chaos Suite (`pytest tests -q --strict-markers`) | **800 passed, 0 failed** |
| Rust Core Crate Tests (`cargo test --workspace`) | **12 passed, 0 failed** |
| Static Lint (`ruff check src tests`) | **0 errors** |
| Integrity-Critical Type Check (`mypy`) | **0 issues across 9 source files** |
| Clean Wheel Build (`pip wheel . --no-deps --no-build-isolation`) | **Passing (`ark_alignment-3.0.0-py3-none-any.whl`)** |

## Explicit Scope Boundaries & Open Gaps (Gear 4 `v4.0.0 Ability`)

- Live 100-case × 2-model API sweeps require higher daily request quotas than free-tier RPM/RPD caps (the 100-case suite is committed & CI-verified; the live multi-provider run executed 16 cases/model cleanly within active quota and recorded all upstream errors transparently).
- Open-weights GPT-2/Pythia patching (`F-06`), Linux `eBPF` kernel telemetry (`F-08` / Item #24), Constitution ensemble loop (Item #26), and gated live tool-agent execution (Item #28) remain tracked in [FAILURES.md](FAILURES.md) for Gear 4 (`v4.0.0 Ability`).

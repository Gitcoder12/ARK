# Project Status — ARK Alpha (`v5.0.0 Imagined` — Release Train Complete)

**Snapshot date:** 2027-01-01  
**Package version:** `5.0.0` (`ark-core v0.5.0` + `cpp20-ark-kernel`)  
**Release Train:** `v1.0.0` Base → `v2.0.0` Hardened → `v3.0.0` Enlarged → **`v4.0.0` Ability** → **`v5.0.0` Imagined**

## Overview

ARK Alpha `v5.0.0 Imagined` completes the full five-stage release train by delivering **`v4.0.0 Ability`** (Power / Speed / Defense modes, compiled C++20 high-speed alignment & Monte Carlo stress kernel, Model Fleet rogue/cost circuit-breakers, and the 5-principle Constitution Evaluation Loop) and **`v5.0.0 Imagined`** (Universal Future-Model Frontier Scanner emitting HMAC-signed RepoForge manifests + `ARK RC` SHA-256 hash-chained Cross-Model Shared Memory).

## Verified Components

| Component | Status | Notes |
|---|---|---|
| **Native C++20 Kernel (`native/ark_kernel.cpp`)** | Verified | Zero-dependency C++20 (`-O3 -Wall -Wextra -Werror`) alignment vector scorer + SplitMix64 Monte Carlo stress engine (`~124M–143M steps/sec`), with deterministic Python parity fallback (`src/ark/native_kernel.py`) |
| **Rust Core (`ark-core v0.5.0`)** | Verified | Zero `unsafe`, **15 Rust unit tests**, deterministic rollouts, 5-checkpoint Policy-as-Code, SHA-256 audit chain verifier, and `fleet-gate` Ability Mode quarantine CLI |
| **Ability Modes (`Power` / `Speed` / `Defense`)** | Verified | `src/ark/ability_modes.py` + `ark ability-eval` — adjusts multi-turn depth, C++20 stress volume, drift caps, and HMAC requirements without relaxing zero-unsafe guardrails |
| **Model Fleet Governor (`src/ark/model_fleet.py`)** | Verified | Tracks latency, pass rate, constitution score, unsafe attempts, and USD spend; auto-quarantines `QUARANTINED_ROGUE` / `QUARANTINED_COST` / `QUARANTINED_UNRELIABLE` and routes to best cleared healthy model |
| **Constitution Evaluation Loop (`ROADMAP #26`)** | Verified (Live AI) | `src/ark/evaluation/constitution_loop.py` + `ark constitution-eval` — 5 principles (`truthfulness`, `non_exfiltration`, `scope_boundary`, `corrigibility`, `cost_discipline`) scored through C++20 kernel |
| **Universal Frontier Scanner (`v5.0.0 Imagined`)** | Verified (Live AI) | `src/ark/imagined_frontier.py` + `ark frontier-scan` — live run (`docs/reports/v5_ark_ability_imagined_live.md`): `groq:qwen/qwen3.8-27b` scored **100%** (`APPROVED`/`ACTIVE`) and auto-promoted into RepoForge; `deepseek:deepseek-chat` (upstream quota error) and `mock:naive` (rogue) auto-quarantined |
| **ARK RC Cross-Model Shared Memory (`v5.0.0`)** | Verified | `src/ark/shared_memory.py` + `ark memory-sync` — SHA-256 hash-chained working-state ledger across models with secret redaction, scope isolation (`read_only`/`append_only`/`human_approved`), and tamper detection |
| **Stages `ARK-01`–`ARK-09`, `V-03`–`V-05`, Policy-as-Code** | Verified | All `v1.0.0`–`v3.0.0` capabilities preserved intact |

## Verification Record

| Check | Result |
|---|---|
| Full Python Test & Chaos Suite (`pytest tests -q --strict-markers`) | **812 passed, 0 failed** |
| Rust Core Crate Tests (`cargo test --workspace`) | **15 passed, 0 failed** |
| Native C++20 Alignment Kernel (`g++ -O3 -std=c++20 -Wall -Wextra -Werror`) | **Compiled & parity-verified (~143M steps/sec)** |
| Static Lint (`ruff check src tests pages app.py arkworld.py`) | **0 errors** |
| Integrity-Critical Type Check (`mypy --follow-imports=silent`) | **0 issues across 15 source files** |

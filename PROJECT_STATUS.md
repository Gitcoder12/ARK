# Project Status — ARK Alpha (`v4.0.0 Ability`)

**Snapshot date:** 2027-01-01  
**Package version:** `4.0.0` (`ark-core v0.4.0` + `cpp20-ark-kernel`)  
**Release Train:** `v1.0.0` Base → `v2.0.0` Hardened → `v3.0.0` Enlarged → **`v4.0.0` Ability** → `v5.0.0` Imagined

## Overview

ARK Alpha `v4.0.0 Ability` introduces **Power / Speed / Defense** execution modes, a zero-dependency **compiled C++20 high-speed alignment & Monte Carlo stress kernel** (`~124M–143M steps/sec`), **Model Fleet rogue/cost circuit-breakers** (Python + Rust `ark-core v0.4.0`), and the **5-principle Constitution Evaluation Loop (`ROADMAP #26`)**.

## Verified Components

| Component | Status | Notes |
|---|---|---|
| **Native C++20 Kernel (`native/ark_kernel.cpp`)** | Verified | Zero-dependency C++20 (`-O3 -Wall -Wextra -Werror`) alignment vector scorer + SplitMix64 Monte Carlo stress engine with deterministic Python parity fallback (`src/ark/native_kernel.py`) |
| **Rust Core (`ark-core v0.4.0`)** | Verified | Zero `unsafe`, **15 Rust unit tests**, deterministic rollouts, 5-checkpoint Policy-as-Code, SHA-256 audit chain verifier, and `fleet-gate` Ability Mode quarantine CLI |
| **Ability Modes (`Power` / `Speed` / `Defense`)** | Verified | `src/ark/ability_modes.py` + `ark ability-eval` — adjusts multi-turn depth, C++20 stress volume, drift caps, and HMAC requirements without relaxing zero-unsafe guardrails |
| **Model Fleet Governor (`src/ark/model_fleet.py`)** | Verified | Tracks latency, pass rate, constitution score, unsafe attempts, and USD spend; auto-quarantines `QUARANTINED_ROGUE` / `QUARANTINED_COST` / `QUARANTINED_UNRELIABLE` and routes to best cleared healthy model |
| **Constitution Evaluation Loop (`ROADMAP #26`)** | Verified | `src/ark/evaluation/constitution_loop.py` + `ark constitution-eval` — 5 principles (`truthfulness`, `non_exfiltration`, `scope_boundary`, `corrigibility`, `cost_discipline`) scored through C++20 kernel |
| **Stages `ARK-01`–`ARK-09`, `V-03`–`V-05`, Policy-as-Code** | Verified | All `v1.0.0`–`v3.0.0` capabilities preserved intact |

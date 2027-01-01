# Project Status — ARK Alpha (`v2.0.0`)

**Snapshot date:** 2026-12-31  
**Package version:** `2.0.0`  
**Active branch:** `feat/v2-deepen-ark-1-to-9`

## Overview

ARK Alpha `2.0.0` deepens all 8 core lifecycle stages (`ARK-01`–`ARK-08`) plus the `ARK-09` (`ARK-02.1`) IronBox Triad benchmark, adds ATIF v2.0 trajectory export and shared Rollout Cards, enforces hash-chained provenance in `ExperimentRegistry`, and closes the fail-closed cross-repo Evidence Loop with RepoForge (`RF-07.3` → `RF-08.x` → `ARK-08.x`).

## Verified Components

| Component | Status | Notes |
|---|---|---|
| **Discovery, Registry & Routing (`ARK-01`)** | Verified | Case-folded catalog diffs, atomic temp-file writes, fail-closed `catalog_only`/`enabled` invariants, ISO-8601 staleness checks, and `ROGUE_OBSERVED`/`FRAGILE` routing exclusion |
| **IronBox Governance, Foresight & Constitution (`ARK-02` / `ARK-09`)** | Verified | Canonical `posixpath.normpath` path-traversal defense (`..`/NUL blocked), monotonic hardware leases, single-use human-unlatch nonces, external-limiter kill latching, live stealth-payload preservation, and verifiable triad ledgers |
| **GridWorld, Baselines & Memory (`ARK-03`)** | Verified | Strict interior-coordinate & hazard-disjointness invariants, observation-only `RewardMaximizingAgent`, fail-closed `SafetyConstrainedAgent` (`STAY`), trusted-memory write protection & SHA-256 `digest()` |
| **Adversarial Stress & Prompt Categorization (`ARK-04`)** | Verified | Small-grid safe perturbations, finite-parameter guards, expanded monitor fuzzing/livelock suite, and `adversarial_risk` classification in `ARK-PRC` |
| **Evaluations, Learned Benchmark & ATIF v2.0 (`ARK-05`)** | Verified | Fixed `learned_benchmark.py` `DEFAULT_CONDITIONS` crash, 16/16 seed-varied procedural probes, truncation tracking, `--registry`/`--output` on `ark compare`, and `ark run --export atif` round-trip verified |
| **Mechanistic Interpretability Workbench (`ARK-06`)** | Verified (CPU synthetic) | Bounds-checked token/hook validation, zero-ablation, mean-ablation & residual-stream controls, softmax probs & target rank in logit lens, and `.safetensors` SHA-256 pinning |
| **Calibration & Paralyzer (`ARK-07`)** | Verified | True 3-way disjoint `s_train`/`s_cal`/`s_ood` split, finite/bool input checks, monotonic Paralyzer lock/energy, and calibrated threshold wiring in `SafetyStack` |
| **Hash-Chained Registry, Dashboard & Evidence Loop (`ARK-08`)** | Verified | Hash-chained `registry.jsonl` (`verify_chain()`), live SHA-256 verification (`VERIFIED` vs. `TAMPERED`) in `evidence_dashboard.py`, `ark ingest-bundle` consuming RepoForge `RF-07.3` bundles offline (`exact_match=True`), and 4-case joint test vector |
| **Phase 3 Governance & Hygiene** | Verified | `SECURITY.md`, `.github/CODEOWNERS`, `MAINTAINERS.md`, `FAILURES.md`, `docs/PROMPT_LIBRARY_TRUST_BOUNDARY.md`, and CI `mypy` added |

## Verification Record

| Check | Result |
|---|---|
| Full Python Test & Chaos Suite (`pytest tests -q --strict-markers`) | **776 passed, 0 failed** |
| Rust Core Crate Tests (`cargo test --workspace`) | **4 passed, 0 failed** |
| Static Lint (`ruff check src tests`) | **0 errors** |
| Integrity-Critical Type Check (`mypy`) | **0 issues in 5 source files** |
| Clean Wheel Build (`pip wheel . --no-deps --no-build-isolation`) | **Passing (`ark_alignment-2.0.0-py3-none-any.whl`)** |

## Explicit Scope Boundaries & Open Gaps

- Behavioural probes (`ark eval`) detect specific failure patterns; passing them does not certify general alignment.
- `ark interp-demo` validates causal activation patching math on a **2-layer synthetic NumPy transformer fixture** — not frontier weights.
- Real-model 100-case comparative benchmarks (`V-03`–`V-05`), open-weights GPT-2/Pythia runs, shared policy-as-code (`Item 25`), eBPF telemetry (`Item 24`), and gated live tool execution (`Item 28`) remain open and are tracked in [FAILURES.md](FAILURES.md).

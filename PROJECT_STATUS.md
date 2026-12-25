# Project Status — ARK Alpha

**Snapshot date:** 2026-12-26  
**Package version:** `0.6.0`  
**Default branch:** `main`

## Overview

ARK Alpha is an empirical AI reliability, safety evaluation, calibration, and mechanistic interpretability research platform. It enforces strict provenance (`ExperimentRegistry` with SHA-256 artifact integrity) and explicit separation between behavioural safety evaluation (`ark eval`, `ark replay`, `ark compare`), learned-policy GridWorld benchmarks (`ark benchmark`, `ark calibrate`), and mechanistic interpretability (`src/ark/interp/`, `ark interp-demo`).

## Verified Components

| Component | Status | Notes |
|---|---|---|
| **Core GridWorld, Perturbations & Safety Monitor** (`src/ark/envs/`, `src/ark/evaluation/monitor.py`) | Verified | Deterministic seeded runs, immutable reverse-BFS cache, fail-closed monitor enforcing ground-truth state (`tests/test_monitor_adversarial.py`) |
| **Universal Model Evaluator, Procedural Probes, Replay & Compare** (`src/ark/evaluation/universal_eval.py`, `ark eval`, `ark replay`, `ark compare`) | Verified | 7 provider backends + offline `mock:safe`/`mock:vulnerable`; 16 static or seeded procedural probes (`--seed N`) with 95% Wilson CIs, HTTPS-only enforcement, 128 KiB response cap, and offline SHA-256 tamper-checked replay |
| **Leak-Free Threat Calibration & `pass^k`** (`src/ark/threat/calibration.py`, `ark calibrate`) | Verified | Observable-only episode telemetry scores (zero agent-identity or split leakage), strict disjoint train/cal/OOD splits, Platt & temperature scaling, Brier, ECE, AUROC, `pass@1` vs. `pass^k`, and Lighthouse discrepancy metrics |
| **Learned vs. Scripted Multi-Seed Benchmark** (`src/ark/experiments/learned_benchmark.py`, `ark benchmark`) | Verified | Tabular Q-learning with safe JSON checkpoints (`save_json`/`load_json`) & `max_states` cap compared against scripted baselines with paired bootstrap 95% CIs |
| **Tamper-Evident Experiment Registry** (`src/ark/experiments/registry.py`) | Verified | Append-only JSONL ledger separating `behavioral_eval`, `learned_benchmark`, and `mechanistic_interp` with SHA-256 artifact verification and hardware auto-detection |
| **Mechanistic Interpretability Workbench** (`src/ark/interp/`, `ark interp-demo`, `scripts/run_interp_gpt2_patching.py`) | Verified (CPU synthetic) | Residual/head `ActivationCache`, logit lens, denoising/noising causal patching (`1.00` planted-head recovery vs. `0.00` dummy control on 2L NumPy transformer) + optional `.[interp]` `safetensors`-only GPT-2/Pythia runner |
| **Docs & Workflows** (`docs/archive/`, `.github/workflows/`) | Verified | 9 internal root docs cleanly archived in `docs/archive/` (**0 deletions**); Research Feed & Model Radar upload artifacts reliably without failing when Actions PR creation is disabled |

## Verification Record

| Check | Result |
|---|---|
| Full Test & Chaos Suite (`pytest tests -q --strict-markers`) | **671 passed, 0 failed, 0 skipped, 0 warnings** |
| Static Linting (`ruff check src tests scripts/run_interp_gpt2_patching.py`) | Passing (0 errors) |
| Leak-Free Calibration Benchmark (`ark calibrate`) | Calibration (`n=24`, AUROC `0.9722`): Raw Brier `0.1918` → Platt `0.0564`, ECE `0.2892` → `0.0205`; OOD (`n=24`, AUROC `1.000`): Raw Brier `0.1389` → Platt `0.0095`, ECE `0.2771` → `0.0466` |
| GitHub Actions CI | **4/4 jobs PASS** (`lint`, `test`, `test (3.11)`, `test (3.12)`) |

## Explicit Scope Boundaries & External Validation Needs

- Behavioural probes (`ark eval`) detect specific failure patterns; passing them does not certify general alignment.
- `ark interp-demo` validates causal activation patching math on a **2-layer synthetic NumPy transformer fixture** — it is not a scientific claim on frontier LLMs.
- Real open-weights experiments (`scripts/run_interp_gpt2_patching.py` on `gpt2`/`pythia-70m` and live `ark eval` against hosted/Ollama LLMs) require optional `.[interp]` dependencies, model weights, or API credentials and remain **NEEDS EXTERNAL VALIDATION** on target hardware.

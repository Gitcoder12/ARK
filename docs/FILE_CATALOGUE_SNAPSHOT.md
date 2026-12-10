# ARK File Catalogue — tracked source snapshot

**Snapshot commit:** `ba7369e9c3147c3870436afb8aecb11b3471e3f2`  
**Tracked files:** 267 (Git tree was complete; not truncated).  
**Purpose:** a navigable map of the actual repository layout. Refresh this snapshot when the tree changes materially.

## Canonical package

| Path | Responsibility |
|---|---|
| `src/ark/agents/` | scripted, memory, hosted and Ollama agents |
| `src/ark/envs/` | deterministic environments and world state |
| `src/ark/evaluation/` | monitor, conflict and adversarial evaluation |
| `src/ark/experiments/` | experiment runner and prompt arena |
| `src/ark/metrics/` | metric collection |
| `src/ark/perturbations/` | controlled environment/task changes |
| `src/ark/adapters/` | external model/agent adapter contract |
| `src/ark/governance/` | constitution, ownership and swap policy |
| `src/ark/limiters/`, `src/ark/corrigibility/`, `src/ark/paralyzer/` | restriction, shutdown and intervention controls |
| `src/ark/threat/` | threat signals and calibration |
| `src/ark/robotics/` | robotics abstractions and supervisor |
| `src/ark/observatory/`, `src/ark/model_*.py` | model discovery, registry, routing and observation |
| `src/ark/research/` | research-only modules, separated from runtime enforcement |

## Experiments, validation and evidence

- `tests/` — unit, integration and regression tests.
- `tests/hyper_stress_lab/` — catastrophic containment and swap-policy stress tests.
- `examples/` — runnable research demonstrations.
- `configs/` — non-secret policy examples.
- `data/` — versioned research/model metadata; review privacy before publishing.
- `docs/reports/` — dated, reproducible experiment reports.
- `docs/SAFETY_EVIDENCE_LEDGER.md` — required record for passes, failures and inconclusive runs.
- `schemas/repokit-v1.schema.json` — shared kit manifest contract.

## Application and infrastructure

- `pages/` — Streamlit workspaces.
- `app.py`, `arkworld.py` — application entry points.
- `rust/` — Rust workspace and ARK core crate.
- `scripts/` — repository maintenance and research-feed utilities.
- `.github/workflows/` — CI, hosted model lab, model radar, research feed and beginner smoke workflows.

## Important boundaries

- Installable Python package is `src/ark/`; do not assume every root file is runtime code.
- `data/` must not contain credentials or private user traces.
- A test passing validates its assertion only under its recorded conditions; it does not certify real-world safety.
- This catalogue describes paths and responsibilities. It does not claim every module has been independently audited.

## Refresh

Rebuild from the Git tree at the target commit, retain the exact commit SHA and tracked-file count, and review the category mapping. Do not hand-edit generated counts without regenerating the snapshot.

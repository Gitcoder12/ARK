# Python Layout and Entry-Point Audit — ARK

**Audited branch:** unified  
**Audited commit:** f94f950497974acaf79ef32bbf3d72e8dee1772f  
**Inventory:** 189 Python files in src/ark/; 3 root-level Python files.

This is a structural/import audit, not a claim that every module is tested or production-ready. New library code belongs in src/ark/.

## Functional architecture

| Responsibility | Canonical location | Role |
|---|---|---|
| Public package API | src/ark/__init__.py | Version and stable top-level exports |
| CLI | src/ark/cli.py and focused CLI modules | Installed ark* commands |
| Agents and environments | agents/, envs/ | Agent implementations and controlled worlds |
| Evaluation and experiments | evaluation/, experiments/, metrics/ | Behaviour measurement, experiment execution and results |
| Governance and constraints | governance/, alignment/, aligner/, corrigibility/, limiters/ | Policy, oversight, shutdown and control prototypes |
| Model integration | adapters/, agents/hosted.py, agents/ollama.py, model_*.py, provider_keys.py | Adapter and model discovery/routing surfaces |
| Research and observability | research/, observatory/, threat/, integrity/ | Research records, evidence and experimental risk indicators |
| User-facing workspaces | dashboard.py, model_dashboard.py, robopia/, harmony/ | Interactive research and simulation interfaces |
| Cross-project integration | integrations/repoforge.py | Narrow ARK–RepoForge integration boundary |

The package also contains focused domains such as memory, perturbations, identity, reasoning, robotics, RAG and power-risk experiments. Keep these within existing package responsibilities; do not create parallel root-level implementations.

## Root-level Python files

| Path | Evidence | Decision |
|---|---|---|
| app.py | Adds src/ to the import path and launches ark.dashboard.render_dashboard. Referenced by feature documentation and CI lint/compile commands. | **KEEP** as the standalone workbench launcher. |
| arkworld.py | Streamlit hub linking to pages/. Documented as the ARKWorld launch command and included in CI lint/compile commands. | **KEEP** as the central hub launcher. |
| test.py | 56-byte Streamlit title stub. Not included in the inspected CI lint/compile command; no current launch instruction found in inspected references. | **RETIREMENT CANDIDATE**; do not delete until the full reference and history check is complete. |

Do not move app.py or arkworld.py into src/ark/: they are application launchers, not library modules, and Streamlit expects stable paths.

## Supporting trees

- pages/: Streamlit page assets; keep coordinated with the root launchers.
- src/utils/: shared utility code outside the ark namespace; inspect import ownership before consolidation.
- integrations/: cross-project integration layer; keep separate from ARK core unless a clear dependency contract justifies a change.
- rust/: separate experimental/native workspace. Its presence does not establish Python parity or runtime replacement.

## Safe organization rules

1. Preserve app.py and arkworld.py while documentation and CI reference them.
2. Keep installable library code in src/ark/; keep Streamlit pages in pages/.
3. Audit src/utils/ imports before moving utilities into the package.
4. Treat test.py as a candidate, not an approved deletion.
5. After any move, update imports, docs and CI, then run editable install, CLI smoke, lint, compile and tests on the exact commit.

**Changes in this audit:** documentation only. No Python files were moved, renamed or deleted.

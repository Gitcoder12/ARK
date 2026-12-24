# Legacy and Compatibility Inventory — ARK

**Branch:** `unified`  
**Policy:** Do not move or delete a path solely because it is outside `src/ark/`. First verify imports, packaging, workflows, documentation links, and user-facing launch commands.

## Canonical package

New installable Python library code belongs in `src/ark/`. The project also has application launchers and supporting trees that serve different roles; they are not automatically obsolete.

## Root-level Python files

| Path | Current classification | Action |
|---|---|---|
| `app.py` | Application entry point / compatibility candidate | Audit imports and deployment references before any move |
| `arkworld.py` | Streamlit ARKWorld launcher referenced by the user guide | Keep until an equivalent supported launcher is verified |
| `test.py` | Unclassified root-level script | Inspect references and behaviour before retaining, relocating, or removing |

## Supporting and parallel paths

- `pages/`: Streamlit application pages; keep as application assets unless the UI is deliberately migrated.
- `src/utils/`: shared utility package outside the main `ark` namespace; audit imports before consolidation.
- `integrations/`: cross-project integration code; keep separate from ARK's core research package.
- `rust/`: experimental/native workspace; not a replacement for the Python reference implementation unless parity and integration are demonstrated.

## Migration sequence

1. Build a tracked-file and import-reference inventory.
2. Identify public imports, console entry points, workflow references, scripts, and documented commands.
3. Add or update tests for any compatibility wrapper or relocated module.
4. Move one coherent group at a time while preserving import compatibility where required.
5. Update documentation and package discovery, then run clean-install, lint, test, and application smoke checks.
6. Remove an old path only after references are gone and the replacement is verified.

No path in this inventory is approved for deletion by this document. Update the table with evidence as each audit is completed.


## Consolidated root documentation

The canonical copies of planning, project-history, architecture, and archived README documents live under `docs/`. Former root paths that were duplicates are retained as short compatibility links. Use `FILE_INDEX.md` to navigate to the canonical documents.


## Functional Python layout audit

See [Python Layout and Entry-Point Audit](architecture/PYTHON_LAYOUT.md) for current root-module classifications, canonical package responsibilities, known conflicts and evidence-backed migration order.

# ARK — File Index

A concise map of the active entry points and primary implementation areas. This is navigation, not a completeness or verification claim.

## Start here

- `README.md` — project overview, installation, current limits
- `START_HERE.md` — first-run navigation
- `docs/USER_GUIDE.md` — operational instructions
- `docs/SUPPORTED_SURFACE.md` — current capability boundary
- `docs/ALPHA_SCOPE.md` — Alpha scope and explicit non-claims
- `docs/RESEARCH_PROTOCOL.md` — reproducible experiment requirements
- `docs/planning/FEATURE_UPGRADE_PLAN.md` — scoped feature priorities
- `docs/planning/COMPANY_FIT.md` — role and company research notes
- `docs/architecture/MODEL_AUDIT_ROUTER.md` — independent review protocol
- `docs/project/README_QUALITY_CHECKLIST.md` — README quality checks
- `docs/archive/README_ADDENDUM_DRAFT.md` — archived README draft
- `docs/architecture/PYTHON_LAYOUT.md` — functional Python layout and import audit
- `docs/LEGACY.md` — compatibility and migration inventory
- `docs/project/` — dated status snapshots, progress estimates and append-only work history

## Package

- `src/ark/cli.py` — primary evaluation CLI
- `src/ark/agents/` — baseline and model-backed agents
- `src/ark/envs/` — synthetic environments
- `src/ark/evaluation/` — runtime evaluation and monitor
- `src/ark/experiments/` — experiment runner and conditions
- `src/ark/metrics/` — episode and aggregate metrics

## Applications and evidence

- `arkworld.py`, `pages/` — Streamlit research hub and pages
- `examples/` — runnable examples
- `tests/` — automated tests
- `.github/workflows/` — CI and research automation
- `rust/` — experimental native workspace; see its README for integration limits

Consult the exact `unified` branch and CI runs for current state. File presence does not imply every module or workflow is independently verified.

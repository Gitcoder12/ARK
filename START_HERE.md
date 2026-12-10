> **New to ARK?** You do not need to read this entire maintainer map first. Open the visual [Start page](docs/index.html), then follow the [5-minute beginner experiment](docs/BEGINNER_GUIDE.md). The first run uses built-in simulated agents and needs no paid API key.
>
> **Four steps:** Start → Try → Understand → Explore. The visual page is a local static page; open it in a browser after cloning the repository.

# ARK — Start Here

ARK is an empirical research framework for evaluating agent behaviour under
goal, reward, memory, instruction and environment perturbations. It is a
research prototype, not a production safety guarantee.

## Ecosystem workbench

- [Tracked file catalogue snapshot](docs/FILE_CATALOGUE_SNAPSHOT.md) — actual paths, canonical package boundaries and module roles.
- [File catalogue rules](docs/FILE_CATALOGUE.md) — how the map is maintained.
- [Ecosystem loadouts](docs/ECOSYSTEM_LOADOUTS.md) — customizable mission, model, routing, language, scope, tool, safety, measurement, evidence and hardware slots, with a starter profile.
- [RepoKit v1 exchange protocol](docs/REPOKIT_PROTOCOL.md) and [manifest schema](schemas/repokit-v1.schema.json) — reusable kits shared with RepoForge and other compatible projects.
- [Safety evidence ledger](docs/SAFETY_EVIDENCE_LEDGER.md) — retain passes, failures, warnings, conditions and measurements.

## First five minutes

1. Read `README.md` for scope, capabilities and limitations.
2. Read `docs/HANDOFF.md` for engineering state.
3. Read `docs/research-plan.md` for research priorities.
4. Read `docs/RESULTS.md` for existing benchmark results and caveats.
5. Read `docs/CONSTITUTION.md` and
   `docs/ARKCHECK_NAVIGATOR_MODEL_PROLIFERATION.md` for governance design.

## Where code belongs

| Area | Purpose |
|---|---|
| `src/ark/agents/` | Baseline and research agents |
| `src/ark/envs/` | Deterministic environments and ground truth |
| `src/ark/evaluation/` | Runtime evaluation and action decisions |
| `src/ark/alignment/`, `src/ark/governance/` | Alignment and governance primitives |
| `src/ark/adapters/` | Generic external-model adapter interface |
| `src/ark/experiments/`, `src/ark/metrics/` | Experiment runners and measurements |
| `src/ark/memory/`, `src/ark/perturbations/` | Memory and stress conditions |
| `tests/` | Regression and integration tests |
| `examples/` | Runnable research demonstrations |
| `pages/` | Streamlit research and demo pages |
| `docs/` | Research plans, architecture and contributor guides |
| `data/`, `configs/` | Versioned non-secret research data and policy examples |

Start new package code under `src/ark/`. Keep experiments in `examples/`
and temporary work in `playground/`; do not add loose Python modules to the
repository root.

## Important implementation boundaries

- `src/ark/adapters/` defines a generic adapter contract; it is not yet a
  plug-and-play catalogue of hosted providers or an integrated live-model
  benchmark runner.
- ARKCheck, Navigator, Magnifier and Defensive Staller in the architecture
  document are proposals. Their runtime launch interception, registry,
  telemetry and containment are not implemented by that document.
- The default benchmark runner uses controlled in-repository agents. Do not
  describe results as tests of current commercial frontier models unless a
  real adapter was used and its exact model/version is recorded.

## Safe contribution workflow

1. Choose one issue or research question.
2. Read its implementation and tests first.
3. Add a failing regression test.
4. Make the smallest coherent change.
5. Run `ruff check src tests pages`, `python -m compileall -q src pages`,
   and `pytest tests -v --strict-markers`.
6. Record seeds, commands, exact results and limitations.
7. Open one focused PR; never merge unrelated feature stacks together.

## Branch policy

- `main` is the only stable integration baseline.
- `feat/<short-name>` — one feature per PR.
- `fix/<short-name>` — one bug fix per PR.
- `docs/<short-name>` — documentation-only work.
- Keep branches that back open PRs.
- After merge, verify the merge commit and main CI before deleting the source branch.
- Compare orphan branches with `main` and preserve unique work before deleting.
- Avoid permanent parallel integration branches and duplicate documentation branches.

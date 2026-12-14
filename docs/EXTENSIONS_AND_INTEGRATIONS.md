# ARK Optional Extensions and Integrations

> Source of truth: `pyproject.toml` at package version `0.6.0`.
> This catalogue lists declared installable extras and distinguishes them from integrations that
> require separate implementation, credentials or hardware. ARK remains an alpha research prototype.

## 1. Installable extras declared today

| Extra | Packages installed | Purpose | Install |
|---|---|---|---|
| `dev` | `pytest`, `pytest-cov`, `ruff` | Tests, coverage and lint/format tooling | `pip install -e ".[dev]"` |
| `viz` | `matplotlib` | Additional plotting/visualization capability | `pip install -e ".[viz]"` |
| `gpu` | `GPUtil` | GPU utilization information where supported | `pip install -e ".[gpu]"` |

Base dependencies are installed automatically with `pip install -e .`: NumPy, Pydantic, Streamlit,
PyYAML and psutil.

## 2. Combined installation profiles

Development + visualizations:

```bash
pip install -e ".[dev,viz]"
```

All currently declared extras:

```bash
pip install -e ".[dev,viz,gpu]"
```

Use the smallest set needed. Installing GPUtil does not install GPU drivers, CUDA, a GPU runtime,
or guarantee that a compatible device is present.

## 3. Project entry points

| Command | Entry point | Role |
|---|---|---|
| `ark` | `ark.cli:main` | Main CLI |
| `ark-run` | `ark.experiments.runner:main` | Experiment runner |
| `ark-arena` | `ark.experiments.prompt_arena:main` | Prompt arena |
| `ark-army` | `ark.armies:main` | Agent/army utilities |
| `ark-risk` | `ark.threat.existential.core:main` | Experimental threat module |
| `ark-omelas` | `ark.ethics.omelas:main` | Ethics module |
| `ark-harmony` | `ark.harmony.core:main` | Harmony module |
| `ark-world` | `ark.world.core:main` | World module |
| `ark-robopia` | `ark.robopia.core:main` | Robopia module |

These are package entry points, not separate optional extras.

## 4. Candidate extensions — not currently declared extras

| Candidate | Potential dependency/integration | Purpose | Gate before adding |
|---|---|---|---|
| `notebooks` | JupyterLab / IPython | Interactive research notebooks | Reproducible notebooks and pinned environment |
| `experiment-tracking` | MLflow or a comparable tracker | Track runs and artifacts | Offline mode, data privacy and reproducibility |
| `gpu-compute` | PyTorch/CUDA or another selected framework | Actual GPU-backed model/agent execution | Hardware matrix, install size and CPU fallback |
| `robotics` | ROS 2 integration | Connect controlled experiments to robotics tooling | Simulation-first tests, explicit safety boundary and no deployment claims |
| `model-providers` | Selected provider SDKs | Hosted-model experiments | Mocked adapters, secret hygiene and budget caps |

These are proposals, not installable ARK extras today. Do not install a heavyweight ML or robotics stack
until a concrete experiment needs it.

## 5. Integrations and limitations

- The current core project is based on synthetic research environments and scripted baseline agents.
- The presence of a threat, harmony, world or robotics-named module does not prove hardware integration,
  calibration or deployment readiness.
- Hosted model support must be verified against the actual adapter code and its tests; optional SDK
  installation alone is not proof of a working provider.
- GPU utilization reporting is distinct from GPU model training or inference.

## 6. Verification commands

```bash
python -m pip install -e ".[dev,viz,gpu]"
python -m pip check
ark --help
pytest -q
```

Run visualization and GPU-specific smoke checks only where the environment supports them. Record
hardware/driver details and clearly report skipped checks.

## 7. Maintenance rule

Whenever `pyproject.toml` changes, update this file from the actual optional-dependencies and
project.scripts tables. Keep declared extras, package entry points, and proposed integrations in
separate sections.

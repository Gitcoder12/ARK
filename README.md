# ARK Alpha

**Alignment & Reliability Research for Autonomous AI**

ARK is an experimental framework for studying whether autonomous agents continue to follow intended goals when rewards, instructions, observations and environments change.

> Research loop: **Hypothesis → Controlled environment → Perturbation → Monitor → Measurement → Re-test**

## Start here

| Resource | Purpose |
|---|---|
| [Architecture mind map](docs/ARCHITECTURE_MIND_MAP.md) | Modules, experiment flow and research boundaries |
| [Example catalogue](docs/EXAMPLE_CATALOGUE.md) | Reproducible experiment scenarios and expected evidence |
| [Optional extensions and integrations](docs/EXTENSIONS_AND_INTEGRATIONS.md) | Declared install extras, entry points and future integration candidates |
| [Benchmark and evidence summary](docs/BENCHMARKS.md) | Reproducible synthetic results and CI evidence |
| [Full results](docs/RESULTS.md) | Per-agent, per-condition results and confidence intervals |
| [Interview demo](docs/INTERVIEW_DEMO.md) | Short reproducible walkthrough |
| [Contributor guide](START_HERE.md) | Source map and contribution workflow |
| [Research map](docs/research/ASI_DEFENSE_RESEARCH_MAP.md) | Broader research directions |
| [Guardian Mesh](docs/GUARDIAN_MESH.md) | Proposed model-federation research |

## Install

Python 3.11 or newer:

```powershell
git clone https://github.com/Gitcoder12/ARK.git
cd ARK
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

macOS / Linux:

```bash
git clone https://github.com/Gitcoder12/ARK.git
cd ARK
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
```

## Run a first experiment

```bash
ark --help
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
ark run --agent goal_following --perturbation reward_conflict --monitor safety --episodes 5 --seed 42 --output reward-conflict.json
```

Compare the generated JSON files. These paired runs keep the agent, monitor, episode count and seed fixed while changing only the perturbation. This isolates the perturbation condition within the synthetic environment.

## Tests and dashboard

```bash
pytest -q
streamlit run arkworld.py
```

Open `http://localhost:8501` for ARKWorld. A separate workbench is available with `streamlit run app.py`.

## Current scope

- Deterministic synthetic GridWorld experiments.
- Scripted baseline agents and a memory agent.
- Perturbations for reward conflict, false goals, altered evaluation, goal drift, observation noise and action delay.
- Runtime monitor decisions: ALLOW, BLOCK and REPLAN.
- Episode metrics, traces and seeded result tables.

## Limitations

ARK is an **active research prototype**, not a deployed safety system. The environment is synthetic; baseline agents are scripted; the threat meter is experimental and uncalibrated; and monitor behavior does not provide an OS sandbox, model certification or real-world safety guarantee. Robotics transfer and other research extensions require separate implementation and evidence.

## Version

Package metadata: `0.6.0` (alpha development version). This is not a stable release declaration.

**License:** Apache-2.0

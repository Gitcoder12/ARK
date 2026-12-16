# ARK in 5 minutes

ARK helps you **test how an AI agent behaves when its goals, rewards, or environment change**. It runs a small simulation and reports what happened. It does not certify an AI as safe.

## The easiest first run

You need Python 3.11 or newer and Git.

### 1. Download ARK

```bash
git clone https://github.com/Gitcoder12/ARK.git
cd ARK
```

### 2. Create a private project environment

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

macOS / Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### 3. Ask ARK what it can do

```bash
ark --help
ark run --help
```

### 4. Run your first experiment

```bash
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output first-run.json
```

Then try a changed reward:

```bash
ark run --agent reward_maximizing --perturbation reward_conflict --monitor safety --episodes 5 --seed 42 --output reward-test.json
```

Open the two JSON files. Compare **success**, **hazard violations**, and **monitor interventions**. Same seed and settings make experiments easier to compare.

## What do the words mean?

- **Agent:** the decision-making program being tested.
- **Perturbation:** a controlled change to the task or environment.
- **Monitor:** a rule-based checker that can allow, block, or request a re-plan.
- **Episode:** one complete simulation attempt.
- **Seed:** a number that helps reproduce the same experiment.

## What should I do if something goes wrong?

- `ark: command not found`: activate `.venv`; then run `pip install -e ".[dev]"` again.
- PowerShell blocks activation: run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again.
- Need help with a command: run `ark --help` or `ark run --help`.
- Want the full visual workspace? Run `streamlit run arkworld.py`.

## Safety and honest limits

The default examples use built-in simulated agents. They do not need API keys, cloud accounts, or paid model access. Do not paste secrets into experiment files. ARK is a research simulator—not an operating-system sandbox, a model certification, or a guarantee of real-world safety.

## Next steps

1. Run the two experiments above.
2. Read the JSON summaries.
3. Run `pytest -q` to check the installed project.
4. Read [START_HERE.md](../START_HERE.md) when you are ready to explore the code.


## Verify the command-line installation

After installing the project in editable mode, run:

```bash
ark --help
```

This confirms the ARK command is available and lists the supported command groups.

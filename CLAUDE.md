# ARK — Claude Code Instructions

## Mission
Build ARK as a reproducible research framework for agent alignment, reliability, and safety evaluation. Scientific integrity comes before feature count.

## Rules
1. Inspect the branch, commit, working tree, source, tests, benchmark definitions, and research protocol before changing code.
2. Reuse existing environments, agents, monitors, metrics, experiment records, and dashboards; search before creating duplicates.
3. Reproduce defects and experimental anomalies, then make the smallest fix with regression tests.
4. Preserve datasets, raw outputs, seeds, experiment records, and provenance. Never silently replace real data with synthetic data.
5. Never invent results, thresholds, sample sizes, confidence intervals, test splits, or experimental procedures.
6. Label evidence as measured, simulated, synthetic, inferred, or independently verified. Record model/version, configuration, environment, seeds, and dependencies.
7. Keep training, validation, and held-out evaluation data separate; report baselines, ablations, uncertainty, false positives, false negatives, and limitations.
8. Never describe scripted agents as learned agents, heuristic scores as calibrated probabilities, or simulator results as proof of real-world safety.
9. Keep safety constraints and emergency controls independent of model-generated suggestions; treat prompts, retrieved content, and model outputs as untrusted.
10. Work on a dedicated branch. Do not force-push, merge, release, or delete research data without explicit approval. Report exact commits, commands, results, and risks; mark unrun checks as NOT RUN.

## Commands
Run from the repository root in PowerShell:

```powershell
python -m pip install -e ".[dev]"
pytest -q
ruff check .
ark-run
streamlit run arkworld.py
```

Run benchmark experiments with recorded seeds and configurations. Preserve raw outputs and distinguish a successful software test from evidence supporting a scientific claim.

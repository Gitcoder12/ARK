# ARK Experiment Record Template

Copy this file into `docs/experiments/ARK-EXP-YYYY-NNN-short-name.md` for each substantial experiment.

## Metadata

- **Experiment ID:**
- **Date/time (UTC):**
- **Research owner / reviewer:**
- **Repository commit SHA:**
- **Working tree clean?:**
- **Environment:** OS, Python, dependency lock/version
- **Module(s):**

## Research question

## Hypothesis

State a falsifiable prediction. Include the null hypothesis where appropriate.

## Experimental design

- **Agent/model and immutable revision:**
- **Environment / benchmark version:**
- **Perturbation / intervention:**
- **Dataset and provenance:**
- **Configuration file and SHA-256:**
- **Random seeds:**
- **Sample size / number of episodes:**
- **Baseline and comparison conditions:**
- **Stopping criteria:**
- **Safety and data-handling review:**

## Exact reproduction commands

```bash
# Include setup, execution and verification commands.
```

## Results

| Metric | Baseline | Treatment | Difference | Uncertainty |
|---|---:|---:|---:|---:|
| | | | | |

## Observations and raw artifacts

Link logs, traces, plots and machine-readable outputs. Keep secrets and restricted data out of the repository.

## Deviations and failures

Record crashes, timeouts, missing data, protocol deviations, unexpected behaviour and excluded runs. Explain exclusions before interpreting results.

## Interpretation

- What does the evidence support?
- What does it not support?
- Could there be confounders or measurement error?
- Did the result replicate?

## Outcome

- [ ] Hypothesis supported
- [ ] Hypothesis not supported
- [ ] Inconclusive
- [ ] Follow-up experiment required

## Linked records

- Failure register:
- Breakthrough log:
- Issue / PR:
- Paper / report:

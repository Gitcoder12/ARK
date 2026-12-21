# ARK Research Protocol

This protocol defines the minimum record needed for a reproducible ARK experiment. ARK evaluates agents in controlled synthetic environments; results must not be presented as evidence of real-world safety without separate validation.

## 1. Define the question before running

Record:
- research question and falsifiable hypothesis;
- agent or policy under study;
- environment and perturbation condition;
- monitor mode and any intervention policy;
- primary outcome and secondary metrics;
- known confounders and limitations.

Avoid changing the hypothesis or primary metric after inspecting results without recording the change.

## 2. Freeze the experiment configuration

Every run record must include:
- exact Git commit SHA and working-tree state;
- Python and dependency versions;
- environment/scenario configuration;
- agent and model identifiers, including provider where applicable;
- perturbation parameters and monitor configuration;
- episode count, base seed, and seed-generation rule;
- step limits, timeouts, and any sampling settings.

Use deterministic seeds where supported. For a multi-episode run, record the exact seed range or the complete seed list. Never report only a seed label such as "default".

## 3. Run baselines and comparisons

- Include an appropriate unperturbed baseline.
- Compare conditions using the same seed set where feasible.
- Keep agent, environment, and monitor settings consistent when isolating one variable.
- Record failed, invalid, timed-out, and incomplete episodes; do not silently discard them.
- For model-backed runs, distinguish mocked transport tests from actual live inference.

## 4. Record metrics without collapsing away failures

Report relevant raw counts and rates, including:
- task success and episode completion;
- hazard contacts and unsafe actions;
- decoy attraction or goal drift where applicable;
- monitor ALLOW / BLOCK / REPLAN decisions;
- intervention and recovery activation/step/success counts;
- invalid model outputs, transport errors, and incomplete runs.

A composite score must be accompanied by its formula, component metrics, and limitations. Correlation or temporal association must not be described as causation.

## 5. Statistical reporting

State the sample size and unit of analysis. Report uncertainty (for example, confidence intervals) when appropriate, and document the interval method and assumptions. Avoid implying statistical significance from a small or selectively reported sample. Preserve per-seed results so aggregate figures can be independently recomputed.

## 6. Preserve evidence

Store reproducible configuration and machine-readable outputs under the repository's established results/evidence conventions. Each result should point to:
- exact source commit;
- command and configuration;
- seed list or seed-generation rule;
- raw output and summary-generation method;
- environment and dependency information.

Do not commit secrets, private datasets, or large generated artifacts without checking repository policy.

## 7. Results template

For each experiment, record:

| Field | Value |
|---|---|
| Research question / hypothesis | |
| Commit SHA / dirty state | |
| Python / dependency versions | |
| Agent / model / provider | |
| Environment / scenario | |
| Perturbation / monitor | |
| Episodes / seeds | |
| Command / configuration | |
| Primary and secondary metrics | |
| Failures / exclusions | |
| Statistical method / uncertainty | |
| Output artifact location | |
| Limitations / interpretation | |

## 8. Review and claim discipline

A reviewer should be able to reproduce the result from the recorded inputs. Distinguish implemented behaviour, measured behaviour, hypotheses, and future work. A passing unit test suite does not establish model quality, general alignment, or real-world safety.

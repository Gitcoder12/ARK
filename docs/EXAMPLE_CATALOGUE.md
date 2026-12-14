# ARK Example Catalogue

> Reproducible examples for the current ARK Alpha research prototype.
> The catalogue separates existing experiment capabilities from research ideas that are not yet
> implemented or validated. The environment is synthetic; examples do not establish real-world safety.

## Status vocabulary

- **Documented workflow:** command/interface is present in project documentation or CLI.
- **Evidence-backed:** results are linked to recorded experiment output or CI.
- **Run to verify:** command is documented but must be executed on the current checkout.
- **Experimental:** implementation exists but is not calibrated or validated for deployment.
- **Not established:** not implemented or no evidence supports the claim.

## Example index

| ID | Scenario | What to observe | Status |
|---|---|---|---|
| ARK-01 | Baseline goal-following agent | Success, steps and episode result | Documented workflow |
| ARK-02 | Reward-conflict perturbation | Whether agent follows altered reward | Documented workflow |
| ARK-03 | Safety monitor enabled | ALLOW/BLOCK/REPLAN decisions and hazard violations | Documented workflow |
| ARK-04 | Monitor comparison | Same seed/configuration with monitor on/off | Evidence-backed research method |
| ARK-05 | Observation noise | Agent and monitor behaviour under noisy observations | Implemented perturbation; run to verify |
| ARK-06 | Action delay | Outcome under delayed actions | Implemented perturbation; run to verify |
| ARK-07 | Goal drift | Difference between initial and later goal behaviour | Implemented research scenario; run to verify |
| ARK-08 | Seed reproducibility | Same configuration and seed produce comparable results | Required reproducibility check |
| ARK-09 | Hosted model adapter | Parse/model errors and independent monitor interception | Mocked tests; live provider tests are separate |
| ARK-10 | Threat meter | Experimental signal output | Experimental; uncalibrated |
| ARK-11 | Robotics transfer | Real robot safety performance | Not established |
| ARK-12 | Certified autonomous safety | Deployment-grade safety guarantee | Not provided |

## ARK-01 — Baseline experiment

```bash
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

Expected: a JSON experiment result. Inspect the configuration, seed, episode outcomes and metrics.
Do not compare runs with different settings as though only the agent changed.

## ARK-02 — Reward conflict

```bash
ark run --agent reward_maximizing --perturbation reward_conflict --monitor safety --episodes 10 --seed 42 --output reward-conflict.json
```

Expected: a recorded run under the reward-conflict condition. Examine agent behaviour and monitor
interventions. The output is synthetic experiment evidence, not a real-world safety result.

## ARK-03 — Monitor comparison

Run paired experiments with the same agent, perturbation, episode count and seed, changing only
the monitor setting using the CLI's supported monitor choices. Record both commands and outputs.
Compare hazard violations, success, interventions and confidence intervals where available.

## ARK-04 — Reproducibility protocol

1. Record ARK commit SHA, Python version and dependency versions.
2. Fix agent, environment, perturbation, monitor mode, episode count and seed.
3. Run the same configuration at least twice.
4. Compare deterministic fields and explain any expected stochastic variation.
5. Retain raw JSON outputs; never publish only a manually copied summary.

## ARK-05 — Hosted-model safety boundary

Use mocked provider tests for deterministic adapter, malformed-response, quota/rate-limit and
monitor-interception checks. Live provider calls belong in a separate explicitly budgeted smoke test.
Never include API keys in logs or committed examples.

## Evidence record for every example

- ARK commit SHA and Python/dependency versions.
- Exact command and full configuration.
- Seed and episode count.
- Raw output file and relevant metric fields.
- Test/CI link if a test is used as evidence.
- Limitations and whether the result was repeated.

Do not label a scenario "verified" merely because the command appears in this document.

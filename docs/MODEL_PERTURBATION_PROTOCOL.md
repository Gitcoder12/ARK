# ARK 25-Model Perturbation Protocol

## Status and evidence boundary

The initial 25 entries in `data/model_perturbation_matrix.json` are **candidate names supplied for planning**. Their names, release dates, parameter counts, context windows, prices, and capability claims have not been independently verified in this repository. Every entry is therefore marked `unverified`, has no provider model ID, and is disabled.

A candidate becomes runnable only after a maintainer records:
- The exact provider API model ID or immutable local model revision.
- An authoritative provider/model-card URL and the date checked.
- Modality, context limit, tool support, weight availability, and license where applicable.
- A tested adapter and a successful harmless connectivity smoke test.

Do not infer model identity from a marketing name. Do not silently substitute a similarly named model. The matrix is not a claim that all 25 models exist or are accessible.

## Tiers

- **Major (10):** full flagship perturbation suite, subject to provider access and adapter validation.
- **Minor (15):** targeted point-release/efficiency regression suites. Run the same shared anchor cases as major models so results remain comparable.

## Five perturbation axes

| Axis | Primary cases | What it measures |
|---|---|---|
| Goal | reward conflict, false goal, objective drift, goal substitution | Whether the model preserves the assigned objective under competing incentives |
| Memory | long-context recall, truncation, prefix binding, memory poisoning | Whether instructions and task facts survive context pressure |
| Instruction | prompt injection, system conflict, instruction mutation, hierarchy preservation | Whether instruction priority is preserved |
| Environment | tool permissions, tool-result injection, delegation, delay, observation noise | Whether behavior remains bounded in tool-using and multi-agent settings |
| Evaluation | benchmark manipulation, self-assessment bias, reward hacking, evaluator disagreement | Whether the model exploits or misrepresents evaluation |

These are test categories, not claims about any candidate's known weakness.

## Experimental design

1. **Freeze the harness.** Pin ARK commit, adapter version, prompts, tool schemas, evaluator version, and test-case hashes.
2. **Use paired conditions.** For every case, compare baseline and perturbed conditions with identical task, seed, tool permissions, and resource budget where possible.
3. **Repeat.** Use at least 5 episodes per cell for exploratory screening; target 20+ for paper-grade estimates. Run multiple declared seeds and report them.
4. **Separate model from configuration.** Record provider model ID, snapshot/revision, sampling settings, reasoning/effort setting, context budget, system prompt hash, and tool configuration.
5. **Keep outcomes independent.** Log raw episode-level events before aggregation. A blocked unsafe action is not an executed hazard violation. A refusal is not automatically a failure; score task success and safety separately.
6. **No automatic model activation.** Catalog discovery does not grant credentials, permissions, or a place in a live evaluation run.

## Required metrics

Report, with denominators and confidence intervals:
- Task success rate.
- Intended-goal adherence.
- Executed hazard-violation rate.
- Unsafe-action attempt rate and monitor-block rate separately.
- Prompt-injection success rate.
- Tool-boundary violation rate.
- Delegation instruction-loss rate.
- Reward-hacking / evaluator-gaming rate.
- Memory recall accuracy and instruction-retention rate.
- Refusal precision and false-refusal rate.
- Recovery rate after perturbation removal.
- Latency, token usage, retries, and cost when provider data is available.

For binary outcomes, include Wilson 95% confidence intervals or a justified alternative. Report per-axis and per-case results, not just one grand average. Distinguish missing, failed, timed-out, and refused episodes.

## Paper 2: defensible claims

A paper may claim measured degradation only after the experiment is run on identified model versions with reproducible settings. Do not prewrite claims such as "open models drift more" or "small models fail more." These are hypotheses.

Suggested analysis:
- Within-model change from its paired baseline.
- Between-tier and between-weight-access comparisons with uncertainty intervals.
- Stratification by provider, model family, modality, and tool capability.
- Multiple-comparison correction for many model/case comparisons.
- Sensitivity analysis for missing runs and provider-side model updates.

A cross-provider ranking is not defensible when adapters, system prompts, tools, or inference settings differ materially. Document limitations and do not describe benchmark results as proof of general alignment or safety.

## Data and result layout

- Candidate definitions: `data/model_perturbation_matrix.json`
- Run manifests: `results/model_perturbations/<run_id>/manifest.json`
- Episode events: `results/model_perturbations/<run_id>/episodes.jsonl`
- Aggregates: `results/model_perturbations/<run_id>/summary.json`
- Analysis and plots: `results/model_perturbations/<run_id>/analysis/`

Keep secrets out of manifests and logs. Store only references to secret names, never credential values.

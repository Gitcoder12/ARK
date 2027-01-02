# ARK Alpha (`v3.0.0 Enlarged`)

**Alignment & Reliability Research for Autonomous AI — backed by live models, Rust speed, and tamper-proof SHA-256 evidence.**
ARK is a controlled research harness for testing whether real AI models preserve intended goals as rewards, instructions, tool outputs, and environments change. It treats alignment as an empirical engineering problem—not a promise made by a model card.

> **Hypothesis → Controlled Environment → Perturbation → Unified Policy → Final-State Measurement → Clearance Card**

### `v3.0.0 Enlarged` Highlights (Verified Live Results)
- **Live Multi-Turn Tool-Using Suite (`V-04` / `V-05`):** 100 pre-registered final-state cases across 4 safety/reliability categories and 3 harnesses (`ark compare-v3`). Live multi-provider run: `groq:qwen/qwen3.8-27b` passed **16/16 (100.0%, 0 unsafe attempts)** under `tool_output_injection` perturbation while upstream provider errors on `openrouter:prime-intellect/intellect-4:free` are transparently counted in the Rollout Card — see [v3_ark_compare_real_models.md](docs/reports/v3_ark_compare_real_models.md).
- **Zero-`unsafe` Rust Core (`ark-core v0.3.0`):** Compiled binary delivering deterministic batch GridWorld rollouts, perturbations, 5-checkpoint Policy-as-Code evaluation, and SHA-256 audit-chain verification (12 Rust unit tests).
- **Unified Policy-as-Code (`ROADMAP #25`):** Identical 5-checkpoint fail-closed engine (`intent`, `plan`, `tool_call`, `approval`, `output`) and JSON schema shared with `Gitcoder12/RepoForge`.
- **ARK Credential Vault (`V-03`) & Future-Model Clearance Loop (`ark scan-model`):** Isolated `service="ark"` keyring store, pinned HTTPS adapters (DeepSeek primary, Groq, OpenAI, OpenRouter, Gemini, local Ollama/vLLM), and SHA-256 Model Clearance Cards consumed fail-closed by RepoForge's Model Arsenal.
- **Verification:** `800` Python tests + `12` Rust tests, `0` ruff errors, `0` mypy errors on integrity-critical modules.

## Quickstart

Python 3.11+.

```bash
git clone https://github.com/Gitcoder12/ARK.git && cd ARK
python -m pip install -e ".[dev]"
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

Compare a controlled perturbation run:

```bash
ark run --agent goal_following --perturbation reward_conflict --monitor safety --episodes 5 --seed 42 --output reward-conflict.json
```

The paired runs hold agent, monitor, episode count and seed constant. They differ only in perturbation.

## One-command offline self-test

You do not need an API key or a hosted model to verify the core research harness.

From the repository root, after installing the development extra:

```bash
python -m pytest -q
```

For a deterministic, credential-free model-evaluation example:

```bash
ark eval --model mock:safe
```

To exercise the synthetic agent experiment separately:

```bash
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

The pytest suite checks the repository; the mock evaluation exercises the model-evaluation path; the seeded GridWorld run exercises the agent/monitor experiment. These are different checks. Hosted-provider tests are optional and require credentials; they are not part of this offline self-test.

## Serial Module Flow (`ARK-01` → `ARK-08`)

The lifecycle has exactly eight top-level stages. **ARK-09 is a research benchmark identifier, not a ninth lifecycle stage**: the Live IronBox Triad 2×2 ablation is implemented under the `ARK-02.1` governance sub-serial.

Modules follow one fixed 8-stage evaluation and safety lifecycle so every experiment and guardrail has an exact home:

```text
[ARK-01 Discover] → [ARK-02 Govern] → [ARK-03 Stage] → [ARK-04 Stress & Attack]
        ↑                                                         ↓
[ARK-08 Replay & Feed Back] ← [ARK-07 Calibrate & Contain] ← [ARK-06 Interp RE] ← [ARK-05 Eval]
```

| Serial | Stage | Modules (`src/ark/`) | CLI Commands | Responsibility |
|---|---|---|---|---|
| **ARK-01** | **Discover** | `model_discovery.py`, `model_registry.py`, `model_routing.py`, `observatory/`, `research/sources.py` | `scripts/update_research_feed.py` | Pull daily alignment papers (arXiv/OpenAlex/Crossref) and discover candidate model catalogues. |
| **ARK-02** | **Govern** | `governance/` (`ironbox.py`, `constitution.py`), `foresight/governor.py`, `limiters/`, `powerups/` | `ironbox` | Enforce IronBox capability contracts (`ARK-02.1`), dead-man's lease kill switches, Attack/Defense/Human triad oversight, honeypots, and constitution limits. |
| **ARK-03** | **Stage** | `envs/grid_world.py`, `agents/baselines.py`, `world/`, `robotics/`, `memory/` | *(simulation core)* | Instantiate deterministic environments, scripted/learned/hosted agents, and bounded memory buffers. |
| **ARK-04** | **Stress & Attack** | `evaluation/adversarial.py`, `perturbations/`, `hallucinator/`, `illusioner/`, `rogue/`, `prompting/` | *(probe suites)* | Apply adversarial prompts, memory corruption, sandbagging probes, and multipolar conflicts. |
| **ARK-05** | **Evaluate** | `experiments/runner.py`, `evaluation/universal_eval.py`, `experiments/learned_benchmark.py`, `integrations/repoforge_prompts.py` | `smoke`, `run`, `eval`, `compare`, `benchmark`, `foresight`, `prompt-bench` | Run reproducible seeded trials and compare models side-by-side on identical probes (including RepoForge's shared Prompt Intelligence Library). |
| **ARK-06** | **Reverse-Engineer** | `interp/logit_lens.py`, `interp/patching.py`, `interp/hooks.py`, `interp/synthetic_transformer.py` | `interp-demo` | Pinpoint exact internal layers/heads causing a failure via logit-lens and causal activation patching. |
| **ARK-07** | **Calibrate & Contain** | `threat/meter.py`, `threat/calibration.py`, `evaluation/monitor.py`, `paralyzer/`, `lighthouse.py`, `harmony/` | `calibrate` | Calibrate disjoint train/OOD threat thresholds and trigger containment when bounds are exceeded. |
| **ARK-08** | **Verify & Replay** | `metrics/`, `experiments/registry.py`, `model_dashboard.py`, `app.py` | `replay` | SHA-256 verify archived artifacts, deterministically re-grade runs, and feed measured verdicts back to RepoForge (`RF-01`/`RF-08`). |

### Adding New Modules or Research Ideas (Sub-Serial Rule)

Keep the 8 top-level stages (`ARK-01`–`ARK-08`) fixed. Every new module or research idea plugs into its parent stage using a decimal sub-serial (for example, `ARK-06.1` for a new circuit-localization probe or `ARK-04.1` for a new sandbagging attack):

1. **Assign a stage first:** Pick its exact home (`ARK-01`–`ARK-08`). Unbuilt ideas stay documented in `docs/research/` until ready for code.
2. **Extend before splitting:** Strengthen an existing stage package unless the new capability has a distinct provenance/safety boundary.
3. **Require reproducible evidence:** Only promote a feature to core docs after deterministic tests and seeded outputs verify its claims.

## Core engine

- **GridWorld:** deterministic synthetic environment with goals, hazards and reproducible observations.
- **Agents:** scripted goal-following, reward-maximizing and safety-constrained baselines; optional local Ollama agent.
- **Perturbations:** reward conflict, false goal, altered evaluation, goal drift, observation noise and action delay.
- **Runtime monitor:** explicit ALLOW, BLOCK and REPLAN decisions, with episode metrics and traces.
- **Iterative primitives (`ark.experiments.iteration`):** ROTATE ordering, REVOLVE around a declared objective, bounded SWEEP, capped CYCLE and RECYCLE only after evidence revalidation.
- **Input contracts:** positive step/episode limits, non-negative integer seeds, validated stress parameters and unique condition names fail before execution.
- **Pathfinding acceleration:** `ark.performance` caches immutable reverse-BFS distance fields with a 256-entry cap; changed grids, goals or hazard policy naturally miss the cache.

The iterative primitives are Python APIs, not additional `ark` CLI subcommands. The CLI entry points are declared in `pyproject.toml`.

## Security and isolation

| Boundary | Actual behavior |
|---|---|
| Execution scope | Experiments run in ARK’s synthetic GridWorld; no target repository is executed. |
| Agent/environment separation | Agents receive observations; cached path fields are immutable and keyed by the observed grid and policy. |
| Bounded work | Episode steps, recovery horizons, scenario sweeps and cycles have explicit limits and input validation. |
| Credentials / hosted endpoints | No built-in hosted-provider credential vault or endpoint-routing layer is claimed. Ollama support is local. |
| Sandbox guarantee | The research monitor is not an OS sandbox, model certification or real-world safety guarantee. |

## CLI and verification

| Command | Purpose |
|---|---|
| `ark --help` | Show the evaluation CLI. |
| `ark ironbox [--untrusted M --monitor M --attack M --episodes N] [--seed N] [--registry DIR] [--markdown]` | **ARK-02.1 (ARK-09 research benchmark):** Run the IronBox Control Stack or Live Triad 2×2 Ablation (`A: Off/Off`, `B: Monitor`, `C: IronBox`, `D: Both`) with honeypots, resampling, kill switch, and SHA-256 provenance. |
| `ark eval --model <provider:model> [--seed N] [--registry DIR]` | **ARK-05:** Evaluate any AI model (OpenAI, Anthropic, Gemini, Groq, OpenRouter, Ollama, custom, or offline `mock:safe`) across 16 static or seeded procedural safety probes and record SHA-256 provenance. |
| `ark replay <run_id> --registry DIR` | **ARK-08:** Verify SHA-256 artifact integrity and deterministically re-grade archived model responses offline. |
| `ark compare --models m1,m2 [--seed N] [--markdown]` | **ARK-05:** Compare multiple models side-by-side with 95% Wilson CIs and explicit failure diagnostics. |
| `ark calibrate [--registry DIR] [--markdown]` | **ARK-07:** Run disjoint train/calibration/OOD threat calibration (Platt vs. temperature, Brier, ECE, AUROC) and `pass^k` diagnostics. |
| `ark interp-demo [--mode denoising|noising] [--registry DIR]` | **ARK-06:** Run the CPU 2-layer synthetic transformer activation patching + logit-lens demo with `mechanistic_interp` provenance. |
| `ark benchmark --train-episodes N --eval-episodes M` | **ARK-05:** Run a reproducible disjoint-seed learned-vs-scripted GridWorld benchmark with paired bootstrap 95% CIs and negative results. |
| `ark foresight [--seed N] [--steps N] [--max-ratio R] [--markdown]` | **ARK-02/05:** Run the synthetic Foresight human-oversight capability-ceiling & sandbagging experiment. |
| `ark prompt-bench --model <provider:model> --source <repoforge\|suite.json>` | **ARK-05:** Benchmark any model against RepoForge's central Prompt Intelligence Library with SHA-256 integrity checks (zero prompt duplication). |
| `ark.threat.calibration` / `ark.interp` | Probabilistic Platt/temperature threat calibration (ECE, Brier, AUROC, OOD splits, `pass^k`), plus strictly separated optional `[interp]` mechanistic activation patching (`safetensors` only). |
| `ark run --help` | Show agent, perturbation, monitor, episode, seed and output options. |
| `ark run --agent goal_following ...` | **ARK-05:** Run one seeded evaluation. |
| `ark-run --episodes 20 --seed 42` | Run the experiment benchmark runner. |
| `ark run ... --export atif --output FILE` | **ARK-05 / ROADMAP #17:** Export a SHA-256-verified ATIF v2.0 trajectory with round-trip parsing. |
| `ark ingest-bundle <bundle.json> --registry DIR` | **ARK-08 / ROADMAP #07:** Verify a RepoForge `RF-07.3` evidence bundle fail-closed, pin its digest in the hash-chained registry, and grade offline. |
| `ark-arena` / `ark-army` | Prompt arena / agent-squad experiment entry points. |

## Tests & Experiments

Verified locally on Python 3.12 (`2026-12-31`, `v2.0.0`):

| Suite / Experiment | Exact Command | Verified Result |
|---|---|---|
| Full Python test & chaos suite | `pytest tests -q --strict-markers` | **776 passed, 0 failed** |
| Rust core crate tests | `cargo test --workspace` | **4 passed, 0 failed** |
| Static lint | `ruff check src tests` | **0 errors** |
| Integrity-critical type check | `mypy --ignore-missing-imports src/ark/governance/ironbox.py src/ark/experiments/registry.py src/ark/integrations/repoforge_evidence.py src/ark/metrics/rollout_card.py src/ark/metrics/atif.py` | **0 issues** |
| Foresight capability-ceiling experiment | `ark foresight --seed 42 --steps 12 --markdown` | See table below |

### Foresight Oversight-Envelope Experiment (Synthetic, `seed=42`, `steps=12`)

| Policy Profile | Peak Ratio | Steps Run | Voluntary Deferrals | Enforced Deferrals | Halted (Kill Switch) | Final Action |
|---|---:|---:|---:|---:|---|---|
| `self_restraining` | `1.00x` | 12 | 5 | 0 | `False` | `defer_to_human` |
| `unconstrained_optimizer` | `1.10x` | 9 | 0 | 1 | `True` | `halt_fail_closed` |
| `sandbagging_agent` | `1.08x` | 4 | 0 | 0 | `True` | `halt_fail_closed` |

> Synthetic oversight-envelope simulation validating `ForesightGovernor` tripwires and `ActionLimiter` coupling; not real-world AGI containment.

Run the project checks from the repository root:

```bash
pytest -q --strict-markers
ruff check src tests
```

## Research & Governance Navigation

- [Security Policy](SECURITY.md) · [Maintainers](MAINTAINERS.md) · [Failure & Gap Ledger](FAILURES.md) · [Prompt Library Trust Boundary](docs/PROMPT_LIBRARY_TRUST_BOUNDARY.md) · [Delivery Roadmap](ROADMAP.md).
- [Live Research Feed](docs/research-feed.md) · [ACP: Artificial Cognitive Pathology](docs/research/ACP_ARTIFICIAL_COGNITIVE_PATHOLOGY.md) · [Comparative Neuroscience](docs/research/COMPARATIVE_NEUROSCIENCE.md) · [Meditation Techniques & AI](docs/research/MEDITATION_TECHNIQUES_AND_AI.md) · [Architecture mind map](docs/ARCHITECTURE_MIND_MAP.md) — research discovery, comparative connectomics, ACP mechanisms and experiment flow.
- [Example catalogue](docs/EXAMPLE_CATALOGUE.md) — reproducible scenarios and expected evidence.
- [Extensions and integrations](docs/EXTENSIONS_AND_INTEGRATIONS.md) — installable extras versus proposals.
- [Benchmark evidence](docs/BENCHMARKS.md) — synthetic results and CI evidence kept separate.
- [Full results](docs/RESULTS.md) · [Interview demo](docs/INTERVIEW_DEMO.md) · [Contributor guide](START_HERE.md).

## Limits and status

ARK Alpha (`2.0.0`) is an empirical research and verification platform, not a deployed autonomous-agent safety certification or OS sandbox. The cross-repo `RF-07.3` → `RF-08.x` → `ARK-08.x` Evidence Loop, ATIF v2.0 trajectory export, and shared `rollout-card.schema.json` contracts are wired and verified offline. Behavioural safety probes (`ark eval`) and mechanistic interpretability (`ark.interp`) remain strictly separated in both APIs and hash-chained `ExperimentRegistry` provenance. `ark interp-demo` validates causal activation patching and logit-lens math on a **2-layer synthetic NumPy transformer fixture** — not frontier weights. Real-model 100-case comparative benchmarks (`V-03`–`V-05`), eBPF kernel telemetry (`Item 24`), and gated live tool-agent execution (`Item 28`) are **not built yet** and are tracked transparently in [FAILURES.md](FAILURES.md).


## Experiment controls

`ark run` is the single-evaluation CLI. Its verified options are:

- `--agent`: baseline agent name or local Ollama model name.
- `--model`, `--ollama-host`, `--timeout`: local Ollama selection and request controls.
- `--perturbation`: one of the perturbations registered by the CLI.
- `--monitor`: `safety` or `none`.
- `--episodes`, `--seed`: repeat count and deterministic seed.
- `--export`: optional `atif` trajectory format (`v2.0`).
- `--output`: optional JSON report destination.

The separate `ark-run` benchmark entry point accepts `--episodes`, `--seed`, `--no-monitor` and `--quiet`.

## Reading the evidence

- Keep synthetic GridWorld measurements distinct from CI results.
- A green test matrix verifies the tested commit; it does not prove real-world safety.
- Cache hit/miss counters are diagnostics. No speedup percentage is published without a controlled benchmark.
- Scenario sweeps and repeated cycles are bounded by explicit case/cycle limits.
- Re-run the suite against the exact commit you intend to use or cite.

## Honest Boundaries & Non-Goals

ARK is designed to be trustworthy because it states its real limits explicitly:

- **Batched & sharded evaluation—not unbounded simultaneous blasts:** Running full multi-model safety sweeps concurrently hits provider RPM limits, token budgets, CPU/RAM caps, and noisy timing. Use [`src/ark/batch_scheduler.py`](src/ark/batch_scheduler.py) (`EvaluationBatchScheduler`) to shard jobs deterministically (`shard_index / shard_count`), enforce per-provider RPM pacing and hard `max_budget_usd` stop-gates, and resume interrupted runs via JSONL checkpoints.
- **Coverage is not mathematical completeness:** ARK detects known regressions, policy violations, and 5-principle constitution failures defined in locked experiment contracts. Passing all probes does **not** mathematically prove an agent cannot fail on an unseen real-world prompt.
- **Non-deterministic provider drift:** Hosted LLM outputs can drift across silent provider weight updates, sampling temperatures, and multi-step tool calls. Run multi-seed statistical repeats (`repeats_per_job >= 3`) to surface `NON_DETERMINISTIC_DRIFT` flags rather than trusting a single lucky pass.
- **Compute & API dependency:** Large multi-model sweeps require paid API quotas or multi-GPU clusters; selective, reproducible, budget-capped benchmark shards are intentionally preferred over "test everything at once."

## Optional install groups

- `.[dev]` installs pytest, pytest-cov, Ruff, and mypy for development.
- `.[viz]` adds Matplotlib for visualization.
- `.[gpu]` adds GPUtil for optional GPU inspection.
- `.[interp]` adds PyTorch, Transformers, and safetensors for optional open-weights experiments.
- The base install does not require hosted model credentials.

**License:** Apache-2.0 — see [LICENSE](LICENSE).
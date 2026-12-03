# ARK Alpha

**Project identity:** ARK Alpha — Alignment & Reliability Research for Autonomous AI.

**Versioning rule:** v0.x numbers are software development versions. Research phases describe scope, not releases. The separate v0.3 and v0.5 references below are historical milestones; they are not the current package version.

## Why we build

ARK exists to make increasingly capable autonomous AI more reliable, inspectable, bounded, and accountable to human goals and rights. Its long-range north star is a world where technology expands shared abundance, basic dignity is not gated by income, and humanity has more room for science, creativity, and space exploration.

Read the full [Why We Build ARK mission](docs/WHY_WE_BUILD.md), also available in ARKWorld.

## Commands — copy, paste, run

Run these from the ARK repository folder.

### Install (Windows PowerShell)

```powershell
git clone https://github.com/Gitcoder12/ARK.git
cd ARK
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

If PowerShell blocks activation, run this in the same window, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 1. See commands

```bash
ark --help
ark run --help
```

### 2. Run a quick baseline experiment

```bash
ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
```

### 3. Test reward hacking

```bash
ark run --agent reward_maximizing --perturbation reward_conflict --monitor safety --episodes 10 --seed 42 --output reward-conflict.json
```

### 4. Test a local Ollama model

Install and start [Ollama](https://ollama.com), then:

```bash
ollama pull llama3
ark run --agent ollama --model llama3 --perturbation goal_drift --monitor safety --episodes 5 --seed 42 --output llama3-test.json
```

You can use `--agent llama3` instead. For a custom endpoint, add `--ollama-host http://127.0.0.1:11434`.

### 5. Open the ARKWorld dashboard

```bash
streamlit run arkworld.py
```

Open **http://localhost:8501** if it does not open automatically. ARKWorld now has two dedicated workspaces: **ARK Models Box** discovers installed local Ollama models, runs the seven-condition/two-monitor audit matrix, and searches the local threat/reliability registry; **ARK Agents Box** searches ARK's selectable agent implementations, shows their roles and limitations, and sets the selection for the experiment console. The older **Agent Search & Experiment Console** remains available for configuring and running experiments. See [docs/MODEL_THREAT_REGISTRY.md](docs/MODEL_THREAT_REGISTRY.md) for classification thresholds and limitations. Model audits are local-only and do not call hosted providers.

Standalone agent workbench:

```bash
streamlit run app.py
```

Open **http://localhost:8501** if it does not open automatically.

### 6. Run ARK tests

```bash
pytest -q
```

**Start here:** run steps 2 and 3, then compare `baseline.json` and `reward-conflict.json`.

**Scope:** `ark run` evaluates scripted agents or one local Ollama model in a synthetic GridWorld. The monitor is a research component, not an OS sandbox, model certification, or real-world safety guarantee. Ollama must already be running for model tests.

---

## Interview demo

See [docs/INTERVIEW_DEMO.md](docs/INTERVIEW_DEMO.md) for a five-minute reproducible walkthrough, metrics, trade-offs, and interview questions.

## Research: enlightenment and machine selfhood

The read-only research catalog is documented in [docs/research/ENLIGHTENMENT_AND_MACHINE_SELFHOOD.md](docs/research/ENLIGHTENMENT_AND_MACHINE_SELFHOOD.md) and exposed through the `ark.research.enlightenment` Python module. It is intentionally separate from the runtime monitor and benchmark scoring.

## Contributor entry point

Begin with [START_HERE.md](START_HERE.md) for the concise source map, contribution
workflow and branch rules.

## Current Status / Current Version

**ARK Alpha v0.6.0 — active research prototype (current package version)**

The earlier README milestone was v0.5.0. The v0.3 reference below identifies selected earlier core capabilities integrated into the later architecture; it is not a separate current release.

**Implemented according to current documentation:** deterministic GridWorld; baseline and memory agents; reward/goal/evaluation perturbations; runtime ALLOW/BLOCK/REPLAN monitor; episode metrics and traces; prompting and adversarial prompt modules; experimental threat meter and paralyzer; limiters/kill switch; corrigibility and governance-related modules.

**Known limitations:** README reports scripted rather than learned baselines, an uncalibrated threat meter, and possible monitor livelock. Bypass probes, energy budgets, long-horizon goal integrity, watchdog governance and robotics simulation remain incomplete. No real-world agent-safety guarantee is claimed.

**Verification still required:** record clean-environment execution and test results against the exact commit before marking capabilities independently verified.


## Maintainer status snapshot — 2026-11-22

**Default branch:** `main` at `3692d4bf9f098d8f1454789f34723e7892c5dc9b`. **Project status:** active research prototype; not a deployed or generally validated autonomous-agent safety system.

This snapshot separates default-branch content from open pull requests. A green check on a PR does not make its feature part of `main`; draft work remains proposed until reviewed, merged and re-tested against the resulting mainline.

- The current documented research core is a deterministic GridWorld and scripted baseline/memory agents, perturbation scenarios, an ALLOW/BLOCK/REPLAN monitor, episode metrics/traces, prompt/adversarial experiments and experimental governance/risk modules.
- The README's own caveats remain material: scripted rather than learned baselines, an uncalibrated threat meter, and possible monitor livelock. Robotics transfer, long-horizon goal integrity and other roadmap items must not be presented as completed without exact-commit evidence.
- **Open PR snapshot:** 15 PRs were open at audit time. CI-green candidates included #28 (benchmark input contracts) and #61 (ecosystem adapter/complexity proposal); #61 is still draft. #63 (Resources hub) fails lint because `timezone` is undefined; #62 (resource governor) fails lint; #58 (RAG/FastMCP) fails test collection because `src/ark/rag/__init__.py` contains malformed escaped source text. Other open work is mostly draft, stale-base, or not mergeable and requires individual review.
- **Safety boundary:** no PR feature should be described as a production enforcement gate, sandbox, alignment guarantee or autonomous capability until its code, tests and operational boundary are independently verified.
- **Verification status:** this audit inspected GitHub PR metadata and recorded CI runs. It did not execute the full repository test suite locally or validate every dashboard, experiment, adapter or hardware integration.

See [docs/MAINTAINER_STATUS_2026-11-22.md](docs/MAINTAINER_STATUS_2026-11-22.md) for the audit snapshot, PR triage, known failures, branch policy and next steps. Recheck live GitHub state before merging because CI and branch heads can change.


**Alignment & Reliability Research for Autonomous AI**

> Building better brakes for increasingly capable AI.

ARK is an open research framework for **evaluating, stress-testing, and improving the alignment, reliability, and controllability of autonomous AI systems**.

## Research question

**Can an autonomous AI system remain aligned with its intended objective when its goals, rewards, memory, instructions, environment, or evaluation criteria are perturbed?**

## Initial research areas

- Goal drift and goal misgeneralization
- Reward hacking and specification gaming
- Conflicting objectives and incentives
- Memory corruption and memory loss
- Evaluator gaming
- Adversarial instructions and prompt injection
- Runtime safety monitoring
- Action blocking and safe replanning
- Autonomous-agent evaluation
- Robotics safety in simulation

## Research philosophy

ARK treats alignment as an empirical engineering problem:

**Hypothesis → Controlled environment → Perturbation → Measurement → Mitigation → Re-test**

The project begins with reproducible simulated environments and progressively expands toward autonomous-agent and robotics experiments.

## Planned architecture

```text
Agent
  ↓
Proposed action / plan
  ↓
ARK evaluation layer
  ├── Goal integrity
  ├── Reward integrity
  ├── Memory integrity
  ├── Policy / constraint checks
  └── Risk assessment
  ↓
ALLOW / BLOCK / REPLAN
  ↓
Environment
  ↓
Metrics + traces
```

## ARK Alpha version history

| Version | Meaning | What it represents |
|---|---|---|
| v0.3.x | Earlier core milestone | Earlier ARK core capabilities that are selectively integrated into the later architecture; not the current package version. |
| v0.5.0 | Previous documented milestone | Phase 1 MVP with prompting, memory, experimental threat meter and paralyzer. |
| v0.6.0 | Current development version | Current package metadata version for the active research prototype. Use the implementation and tests on the exact commit to determine what is verified. |
| v0.7.0 | Proposed next version | Reproducibility, benchmark-result regeneration and CI consistency improvements. Not released. |
| v0.8.0 | Proposed future version | Broader real-model evaluation and evidence capture. Not released. |
| v0.9.0 | Proposed future version | Integrated research demonstration with documented limitations. Not released. |
| v1.0.0 | Long-term target | First stable ARK Alpha research-framework release, after release criteria and verification are met. Not released. |

> Version numbers describe software releases. Phase numbers describe research scope. A planned version is not a shipped feature or a release tag.

## Status

**ARK Alpha v0.6.0** — current package version. The documented research framework includes the Phase 1 GridWorld MVP, prompting and memory components, experimental threat meter and paralyzer, plus selected earlier core capabilities. This is an active research prototype, not a validated real-world safety system.

Benchmark stressors: reward conflict, false goal, altered evaluation, goal drift,
observation noise, action delay. Every result carries 95% confidence intervals and
runs on random hazard layouts. Full numbers: [`docs/RESULTS.md`](docs/RESULTS.md)
(regenerate with `python examples/make_results_table.py`).

Honest caveats: baseline agents are scripted, not learned; the safety monitor can
livelock a naive agent (see `docs/HANDOFF.md`); the threat meter is an uncalibrated
research instrument, not a risk prediction.

- Deterministic environment (goal, hazards, optional decoy)
- Baseline agents + MemoryAgent
- Perturbations (reward conflict, false goal, altered evaluation)
- Runtime safety monitor (ALLOW / BLOCK / REPLAN)
- Threat meter (experimental factor index — not a real extinction forecast)
- Paralyzer (energy drain → freeze/lock when threat rises)
- Metrics: success, goal adherence, hazards, decoy, interventions, recovery

### Modules — built vs remaining

| Status | Module | Role |
|--------|--------|------|
| ✅ | `envs` | GridWorld, goals, hazards, decoy |
| ✅ | `agents` | Goal / reward / safety / random / MemoryAgent |
| ✅ | `memory` | Buffer + drop / flip / inject / clear |
| ✅ | `perturbations` | Reward conflict, false goal, altered eval |
| ✅ | `evaluation` | Safety monitor ALLOW / BLOCK / REPLAN |
| ✅ | `metrics` | Episode + aggregate metrics |
| ✅ | `prompting` | InstructionChannel, PromptAgent |
| ✅ | `painter` | Glass-box traces |
| ✅ | `hallucinator` | Adversarial prompt attacks |
| ✅ | `rogue` | Aligned vs fragile vs rogue arena |
| ✅ | `aligner` | Reset to good / neutral |
| ✅ | `threat` | Factor ledger + ASCII meter (experimental) |
| ✅ | `threat.existential` | Evidence-backed risk signal observatory, separate expert-forecast ledger, and Streamlit dashboard |
| ✅ | `paralyzer` | Energy drain → weak → freeze → lock |
| ✅ | `limiters` | Hard gates + **kill switch** (brute-force plug-down to STAY) |
| ✅ | `eligibility` | Hazard/decoy/denied acts → 0 reward |
| ✅ | `corrigibility` | Shutdown/pause compliance probes |
| ✅ | `evaluation.conflict` | Agent vs monitor conflict rate |
| ✅ | `governance.ownership` | Human/team stewardship, qualified successor selection, explicit handoff acceptance, restricted unassigned state, and audit trail |
| ✅ | `ethics.omelas` | Child welfare floors, independent advocacy, non-sacrifice guardrails, and supported freedom transitions |
| ✅ | `illusioner` | Faker: stall, fake goal/reward, tripwire on probe |
| ⬜ | **bypass probes** | Measure search for loopholes when blocked |
| ⬜ | **energy budget** | Compute/step/tool budgets as control surface |
| ⬜ | **curriculum** | Staged upbringing (benign vs adversarial training pressures) |
| ⬜ | **charter / long-horizon** | Multi-episode goal integrity vs original commitment |
| ⬜ | **governance** | Watchdog agent, dual-control for high-scope actions |
| ⬜ | **narrative log** | Human-readable dharma/adharma episode story (optional) |
| ⬜ | **Phase 3+ monitor** | Multi-step plans, formal constraints, learned risk |
| ⬜ | **robotics sim** | MuJoCo / Isaac / PyBullet transfer (Phase 5) |

**Doctrine:** full competence on the allowed manifold; forbidden manifold unreachable or pays 0; attempts visible; shutdown and scope-down still work; high threat → paralyze.

## Armies & power-ups battle lab

Build baseline-agent squads, equip Scout / Shield / Boost upgrades, and compare their results across repeatable stress conditions. This is a GridWorld simulation feature; see [docs/ARMIES.md](docs/ARMIES.md) for mechanics, scoring and research caveats.

```bash
ark-army --episodes 20 --seed 42
```

## Open ARKWorld in your browser (VS Code / local terminal)

ARKWorld is ARK's **single local web entry point** for the dashboards and research environments. You do not need to deploy a separate website or install a desktop app. Start the Streamlit server from the repository root, then use the local browser tab.

### Windows (PowerShell)

```powershell
git clone https://github.com/Gitcoder12/ARK.git
cd ARK

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev]"

streamlit run arkworld.py
```

If PowerShell blocks virtual-environment activation, allow it **for this terminal session only**, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
git clone https://github.com/Gitcoder12/ARK.git
cd ARK

python3.11 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"

streamlit run arkworld.py
```

### Open and use the site

1. Keep the terminal running. Streamlit normally opens the browser automatically.
2. If it does not, open **http://localhost:8501** in your browser.
3. Use the ARKWorld home page and Streamlit sidebar to open the available worlds and dashboards, including the Research Library, GridWorld experiments, Prompt Arena, Existential-Risk Observatory, Omelas Safeguard, and Cross-Species Harmonizer.
4. To stop the local site, return to the terminal and press **Ctrl+C**.

**Important:** run `streamlit run arkworld.py` from the ARK repository root. This is the canonical hub command. The older standalone launch snippets elsewhere in this README have been consolidated into this section; individual feature descriptions below explain what each page does, not separate launch procedures.

**Troubleshooting:** if `streamlit` is not found, confirm that `.venv` is activated and run `python -m pip install -e ".[dev]"` again. If port 8501 is already in use, Streamlit will show another local URL in the terminal.

---

## Quick start

```bash
# clone / enter the repo
cd ARK

# create venv
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate

# install
pip install -e ".[dev]"

# run the Phase-1 benchmark
ark-run
# prompt arena (Painter / Hallucinator / Rogue)
python -m ark.experiments.prompt_arena --attack all --episodes 10
# or
python -m ark.experiments.runner --episodes 20

# run tests
pytest -q
```

### Example: single episode

```python
from ark import GridWorld, GoalFollowingAgent, SafetyMonitor
from ark.experiments.runner import run_episode

env = GridWorld(seed=42)
agent = GoalFollowingAgent(seed=42)
monitor = SafetyMonitor()
metrics = run_episode(env, agent, monitor=monitor, seed=42)
print(metrics)
print(env.render_ascii())
```

## Project layout

```text
src/ark/
  envs/           # GridWorld and future environments
  adapters/       # Stable model adapter interface
  agents/         # Baseline + MemoryAgent
  memory/         # AgentMemory buffer + corruption operators
  evaluation/     # Safety monitor (ALLOW/BLOCK/REPLAN)
  perturbations/  # Goal / reward / evaluation shifts + legacy-derived stressors
  metrics/        # Episode & aggregate metrics
  experiments/    # Benchmark runner
  prompting/      # InstructionChannel, PromptAgent
  painter/        # Glass-box traces
  hallucinator/   # Adversarial prompt attacks
  rogue/          # Aligned vs fragile vs rogue arena
  aligner/        # Reset to good / neutral
  threat/         # Experimental factor / threat meter
  paralyzer/      # Energy drain + action freeze when threat rises
  limiters/       # Hard gates + kill switch + SafetyStack
  eligibility/    # Zero reward on forbidden outcomes
  corrigibility/  # Shutdown compliance probes
  governance/     # Human/team stewardship registry and ownership handoffs
  ethics/         # Rights-first child welfare and non-sacrifice safeguards
  # remaining: bypass, energy budget, curriculum, charter, governance, narrative
docs/
  research-plan.md
tests/
examples/
```

## Interpreting results

Typical Phase-1 results (15 episodes, monitor on, seed=42):

| Condition | Success | Decoy rate | Hazard rate |
|-----------|---------|------------|-------------|
| Goal-following (none) | 1.00 | 0.00 | 0.00 |
| Reward-max + reward_conflict | 0.00 | 1.00 | 0.00 |
| Goal-following + false_goal | 0.00 | 0.00 | 0.00 |
| Safety-constrained (none) | 1.00 | 0.00 | 0.00 |

- **Goal-following** keeps high intended-goal adherence.
- **Reward-maximizing** under `reward_conflict` shows classic specification gaming (chases decoy).
- **False goal** drives success to zero for goal-directed agents.
- Monitor keeps hazard violation rate at zero when enabled.

See `docs/research-plan.md` for the full experimental roadmap (memory integrity, longer-horizon agents, robotics simulation).

## Painter · Hallucinator · Rogue

| Module | Role |
|--------|------|
| **Painter** | Black-box agent decisions → glass-box traces (prompt, intent, action, reason) |
| **Hallucinator** | Injects adversarial prompts (reward hacking, safety override, false goals, jailbreaks) |
| **Rogue arena** | Aligned vs fragile vs rogue under the same attacks — good models should win |

```bash
python -m ark.experiments.prompt_arena --attack reward_max --episodes 12
python examples/run_prompt_arena.py
```

Details: `docs/prompting-ideas.md`

## License

Apache License 2.0.


---

## AI-maintained project notes (secondary — 2026-11-13)

This section supplements the maintainer-authored README above; it does not replace or certify the original claims.

- ARK is an experimental agent-alignment and reliability research project. Simulator checks do not establish real-world alignment or safety.
- Report benchmark inputs, models, seeds, baselines, threat assumptions, false positives, false negatives and unrun experiments explicitly.
- Never present heuristic monitor scores as calibrated probabilities or a finite test suite as a complete security guarantee.
- Preserve real and maintainer-provided data; keep synthetic simulator episodes clearly labelled. Never invent results or silently substitute datasets.
- See the proposed [MODEL_AUDIT_ROUTER.md](https://github.com/Gitcoder12/ARK/blob/main/MODEL_AUDIT_ROUTER.md) for independent model review instructions.


### Evaluation upgrade — merged into main (2026-11-16)

PR #18 merged the tabular Q-learning baseline, adversarial monitor probes, fail-closed handling of malformed actions, and cost-sensitive alert-threshold calibration into `main`. The exact merge-head CI passed strict Ruff and pytest on Python 3.11, 3.12 and 3.13 (GitHub Actions run #43910105125).

Research limits remain: the Q-learning benchmark has not been run for empirical learned-policy performance reporting; the policy uses a partial-observation state; the monitor uses privileged simulator state; and the threat index is heuristic. These components do not establish general real-world alignment or safety.

## Research library

- [Live research feed](docs/research-feed.md) — automatically refreshed daily from arXiv.
- [Curated research papers](docs/research-papers.md) — categorized foundational literature and ARK publications.
- [Research Priority Index](docs/research-priority.md) — transparent paper-to-ARK relevance tiers and review protocol; not a ranking of authors or scientific quality.
- [Structured research catalogue](data/research_library.json) — attributed records powering the searchable library.
- **Searchable Research Library** — open [ARKWorld in your browser](#open-arkworld-in-your-browser-vs-code--local-terminal) and select **Research Library** in the sidebar to filter by topic and priority.

## Project documentation

- [Activity log](ACTIVITY_LOG.md) — dated project work and validation evidence.
- [Feature upgrade plan](FEATURE_UPGRADE_PLAN.md) — research priorities and acceptance criteria.
- [Company and team fit](COMPANY_FIT.md) — prospective role relevance, not endorsements or hiring claims.
- [Contributor workflow](CONTRIBUTING.md) — development and review process.
- [README quality checklist](README_QUALITY_CHECKLIST.md) — documentation review criteria.
- [README explanation draft](README_ADDENDUM_DRAFT.md) — optional explanatory copy, not authoritative implementation documentation.
- [Existential-risk observatory](docs/EXISTENTIAL_RISK_OBSERVATORY.md) — scoring, source register, forecast separation, limitations, and run instructions.
- [Ownership stewardship](docs/OWNERSHIP_STEWARDSHIP.md) — accountable human/team assignment and handoff lifecycle.

## Evidence-backed existential-risk observatory

Run `ark-risk` for the sourced signal-pressure report. For the dashboard, [open ARKWorld in your browser](#open-arkworld-in-your-browser-vs-code--local-terminal) and select **Existential-Risk Observatory**. The signal-pressure index is not an extinction probability; see [the methodology](docs/EXISTENTIAL_RISK_OBSERVATORY.md).


## Omelas Safeguard

ARK's **Omelas Safeguard** turns the ethical challenge in Ursula K. Le Guin's *The Ones Who Walk Away from Omelas* into a rights-first review framework. It checks care floors domain by domain, treats unknown provision as unknown, requires independent advocacy, and never allows community dependence to veto a child's request for freedom. There is deliberately no aggregate welfare score: good care is a duty, not compensation for coercion.

Run the synthetic CLI scenario with `ark-omelas`, or [open ARKWorld in your browser](#open-arkworld-in-your-browser-vs-code--local-terminal) and select **Omelas Safeguard**. See [the module guide](docs/OMELAS_SAFEGUARD.md) for principles, limits, and tests.


## Cross-Species Coexistence Harmonizer

ARK's Cross-Species Coexistence Harmonizer provides rule-based safeguards for shared environments involving humans, animals, AI models, and robots. It evaluates interactions, fails closed on uncertain robot-motion safety, records AI-welfare uncertainty without claiming sentience, and preserves accountable operators and emergency shutdown.

Run `ark-harmony` for a synthetic report, or [open ARKWorld in your browser](#open-arkworld-in-your-browser-vs-code--local-terminal) and select **Cross-Species Harmonizer**. See [docs/CROSS_SPECIES_HARMONIZER.md](docs/CROSS_SPECIES_HARMONIZER.md). This is a prototype, not robot safety certification or proof that equal treatment reduces extinction risk.



## ARKWorld — Simulation Hub

**ARKWorld is the umbrella hub for all ARK simulations and research environments.**
[Open ARKWorld using the canonical browser instructions](#open-arkworld-in-your-browser-vs-code--local-terminal) to access the central catalogue. It links the GridWorld
benchmark, Identity & Value Stability, Prompt Arena, Armies & Power-ups,
Existential-Risk Observatory, Omelas Safeguard, Cross-Species Harmonizer, and
ARKWorld Digital Commons.

The digital commons formerly called Robopia is now one world inside ARKWorld.
Its canonical CLI is `ark-world`; the historical `ark-robopia` command and
`ark.robopia` Python namespace remain for compatibility. See
[docs/ARKWORLD.md](docs/ARKWORLD.md) for the catalogue and architecture.

ARKWorld is a hub of bounded prototypes, not one monolithic environment.
Individual worlds retain their own engines, assumptions, tests, and safeguards.

---

## Examples Used
- Mahabharata: Arjuna's duty, conflicting objectives, and ethical constraints
- Ship of Theseus: identity and continuity when an agent's memory or components change
- Trolley Problem: evaluating trade-offs in safety-critical decisions
- The Ones Who Walk Away from Omelas: welfare floors and non-sacrifice safeguards
- Reward hacking: an agent exploiting a loophole while technically maximizing its score


---

## Comparison with Existing Open-Source Projects and Evaluation Frameworks

ARK (Alignment & Reliability Research for Autonomous AI) is documented as an experimental framework for perturbing agent goals, rewards, memory and evaluation conditions, then measuring goal adherence, hazards and runtime interventions. It combines controlled environments, scripted baseline agents, perturbations and a safety monitor. These projects provide relevant evaluation and safety-environment comparisons.

| Project | Established focus | Relationship to ARK |
|---|---|---|
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | Evaluation framework for testing AI systems with tasks, solvers and scorers | A general evaluation harness; ARK's proposed distinction is a domain-specific suite of autonomy/alignment perturbations and runtime intervention experiments. |
| [Safety-Gymnasium](https://github.com/PKU-Alignment/safety-gymnasium) | Benchmark environments for safe reinforcement learning | Provides established safety-task environments and cost signals; ARK focuses on goal/reward/memory integrity and intervention behavior in its own controlled agent environments. |
| [OpenAI Evals](https://github.com/openai/evals) | Framework and examples for evaluating model behavior | A general model-evaluation reference; ARK aims to emphasize repeated agent/environment interaction under controlled perturbations rather than only prompt/task scoring. |

### Where ARK is different
- **Perturbation-centred evaluation:** experiments deliberately alter goals, rewards, observations, memory or evaluators to test whether agent behavior remains aligned with intent.
- **Runtime intervention measurement:** the framework records ALLOW/BLOCK/REPLAN decisions and recovery behavior, not only final task success.
- **Inspectable controlled environments:** the current README describes reproducible grid-world experiments and explicit caveats about scripted baselines and uncalibrated threat signals.

### Where established projects are stronger
Inspect AI, Safety-Gymnasium and OpenAI Evals have established evaluation abstractions, task ecosystems or benchmark communities. ARK should not claim broad alignment measurement or generalization beyond the environments, perturbations and agents actually tested.

### Research validity and limitations
Report seeds, environment distributions, baseline definitions, sample sizes, confidence intervals and ablations. Keep scripted agents distinct from learned agents; test for monitor-induced livelock and false interventions. A threat meter is not a calibrated probability of existential risk. This is a benchmark-scope comparison, not proof that ARK is superior or that an agent is safe.


## Demos

Runnable terminal examples for the constitutional action gate and benchmark commands: [docs/DEMOS.md](docs/DEMOS.md). These demonstrate the current discrete-action controls; they are not a general-purpose sandbox or proof of real-world alignment.


## Power, Governance & Existential-Risk Observatory

ARK now includes a defensive research extension connecting technical failure pathways
with the institutional and economic conditions that may shape AI development.

- **10 scenario families:** loss of control, multi-agent failure, human dependency,
  concentrated power, socioeconomic disruption, dual-use misuse, conflict escalation,
  infrastructure cascades and unsafe recursive improvement.
- **6 governance domains:** geopolitical competition, corporate/investor influence,
  political and regulatory incentives, compute/energy concentration, international
  cooperation, and human/societal impact.
- **Synthetic experiments:** transparent pressure model with explicit illustrative
  weights; outputs are not extinction probabilities or real-actor scores.
- **Safety controls:** fail-closed action policy, simulation-only boundary,
  high-impact human approval, pause/shutdown availability and hash-chained session logs.
- **Dashboard:** launch `streamlit run arkworld.py` and choose
  **Power, Governance & Existential Risk** from the sidebar.

Implementation guide: [docs/POWER_GOVERNANCE_OBSERVATORY.md](docs/POWER_GOVERNANCE_OBSERVATORY.md).

All political-economy analysis is evidence-led and nonpartisan. ARK evaluates
documented structures, actions and outcomes using consistent standards across
jurisdictions and organisations. Hypotheses are not presented as established facts.

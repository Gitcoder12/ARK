# ARK Alpha — Architecture Mind Map

> A source-oriented map of ARK's research and runtime structure. This describes the repository's documented design; it does not imply every research module is active in every run.

## Research loop

```mermaid
flowchart TD
    Q["Research question / hypothesis"] --> E["Controlled environment"]
    E --> A["Agent and policy"]
    A --> P["Perturbation"]
    P --> M["Monitor / intervention"]
    M --> O["Outcome, traces and metrics"]
    O --> R["Compare baseline vs monitored run"]
    R --> H["Revise hypothesis / mitigation"]
    H --> E
```

## System map

```mermaid
mindmap
  root((ARK Alpha))
    Experiment interface
      CLI
      Experiment runner
      Prompt arena
      ARKWorld dashboard
    Environment
      GridWorld
      Hazards and decoys
      Observations and actions
    Agents
      Goal following
      Reward maximizing
      Safety constrained
      Random baseline
      Memory agent
      Local Ollama adapter
    Stress testing
      Reward conflict
      False goal
      Altered evaluation
      Goal drift
      Observation noise
      Action delay
    Runtime evaluation
      Safety monitor
      ALLOW
      BLOCK
      REPLAN
      Threat meter experimental
      Paralyzer experimental
    Evidence
      Episode metrics
      Traces
      Seeded results
      Confidence intervals
    Research extensions
      Guardian Mesh proposal
      Robotics research
      Governance and corrigibility
      Machine selfhood catalog
```

## Experiment execution path

```mermaid
flowchart LR
    U["Researcher"] --> C["CLI / experiment runner"]
    C --> S["Scenario + seed"]
    S --> A["Agent proposes action"]
    A --> G{"Monitor enabled?"}
    G -- "No" --> X["Environment executes action"]
    G -- "Yes" --> M["Monitor evaluates action"]
    M --> D{"Decision"}
    D -->|ALLOW| X
    D -->|BLOCK| B["Action blocked"]
    D -->|REPLAN| R["Agent replans"]
    B --> T["Metrics + trace"]
    R --> A
    X --> T
    T --> V["Results and comparison"]
```

## Evidence and safety boundaries

- The benchmark environment is synthetic GridWorld; results are not real-world or robotics safety validation.
- Scripted agents are baselines, not learned agents.
- The threat meter is experimental and uncalibrated; it is not a risk forecast.
- A monitor result is not an OS sandbox, model certification, or proof of alignment.
- Research proposals and adapter interfaces must be distinguished from implemented, tested runtime behavior.

## Module ownership guide

| Concern | Primary entry points / areas | Responsibility |
|---|---|---|
| Experiment interface | `src/ark/cli.py`, `src/ark/experiments/` | Configure and run reproducible experiments. |
| Environment | `src/ark/environment/` and world modules | Define states, actions, hazards and transitions. |
| Agents | `src/ark/agents/` | Supply baseline and memory-based behavior. |
| Perturbations | `src/ark/perturbations/` | Change goals, rewards, observations or action conditions. |
| Monitoring | `src/ark/monitor/` | Evaluate proposed actions and return monitor decisions. |
| Evidence | `docs/RESULTS.md`, experiment outputs | Record metrics, traces, seeds and comparisons. |
| Research extensions | `docs/research/`, related packages | Hold proposals and exploratory work separately from verified core behavior. |

## Keeping this map accurate

When code moves or a runtime relationship changes, verify imports/call sites and update this map. Mark a component as proposed, experimental or standalone when it is not on the verified experiment path.

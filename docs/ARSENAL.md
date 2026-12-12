# ARK Arsenal

ARK Arsenal is the campaign-planning and governance layer for four defensive
simulation divisions:

- **ARMADA** — coordinated agent-boundary and trust tests.
- **ARMAGEDDON** — synthetic resource, outage, integrity and recovery stress.
- **ARCHER** — precise surface, dependency, configuration and provenance checks.
- **ARSENAL** — cross-cutting AI safety, evidence consistency and campaign policy.

## Current implementation

`ark.arsenal` provides a typed registry of 17 mode specifications and a
reproducible campaign planner. Campaigns are plan-only and scoped to synthetic
fixtures. This first increment does not execute probes, launch agents, access
networks, modify repositories or claim that a target is secure.

## Quick start

```python
from ark.arsenal import build_campaign

plan = build_campaign("night-watch", seed=42)
for mode in plan.modes:
    print(mode.mode_id, mode.name, mode.objective)
```

## Safety and evidence

Execution adapters must be separately reviewed and must enforce explicit
scope, resource budgets, isolation, approval and stop conditions. Record the
commit, seed, fixture version, tool version, findings and verification result.
A missing measurement is **unknown**, never a pass.

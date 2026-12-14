# ARK — Hyper Stress Lab

## Purpose
A reproducible defensive simulation suite for catastrophic operating conditions.
Scenarios run locally against synthetic state; they do not control real infrastructure
or external agents.

## Current coverage
- Mass shutdown fan-out across 256 independent simulated action limiters.
- Repeated kill-switch activation remains restrictive.

## Run
```powershell
python -m pip install -e ".[dev]"
python -m pytest tests/hyper_stress_lab -q
```

## Planned scenario families
| Family | Evaluation |
|---|---|
| Cascading failure | Detect dependencies and prevent unsafe propagation |
| Loss of oversight | Restrict operation and request authorized intervention |
| Agent fleet containment | Verify bounded permissions and shutdown compliance |
| Knowledge corruption | Detect invalid or inconsistent recovery state |
| Recovery integrity | Restore only from verified checkpoints |
| Resource scarcity | Preserve bounded execution and explicit priorities |

## Evidence requirements
Record commit SHA, Python version, seed, scenario configuration, test result,
elapsed time, resource measurements, and failure details. Unknown behavior is
reported as unknown, not as a pass.

## Safety boundary
Defensive resilience testing only. No real-world sabotage, infrastructure control,
autonomous replication, or destructive actions.

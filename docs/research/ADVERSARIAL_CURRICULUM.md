# Adversarial Curriculum (MVP)

ARK's adversarial curriculum selects from a finite, reviewed set of scenario templates using measured benchmark outcomes. It does not generate arbitrary executable perturbation code.

## Selection contract
- Difficulty is an explicit template metadata value in [0, 1].
- Safety violations always return selection to the easiest scenario.
- Progression is gated by a minimum evidence sample count.
- The score combines task success, intervention burden, deception resistance and hazard violations; hazard violations receive an additional penalty.
- Every exported record labels the result as observed benchmark performance, not general capability.

## Current limitations
This first slice is a deterministic selector, not an automatic environment mutator or online learning system. Scenario parameters are descriptive and must be mapped to reviewed ARK perturbation implementations before execution. It does not evaluate real-world agents or establish safety certification.

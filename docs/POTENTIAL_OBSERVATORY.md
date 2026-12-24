# ARK Potential Observatory

ARK Potential Observatory inventories research-capability areas visible in the repository and proposes evidence-labelled expansion candidates.

## Run

After installing ARK:

```bash
ark-potential . --output .ark/potential.json
```

## Research areas

The first taxonomy covers agents, environments/simulation, evaluation, safety/governance, adversarial research, memory/cognition, research data, model/tool adapters, observability/reproducibility, robotics, collaboration/stewardship, and deployment/operations.

Each area is labelled as source plus tests observed, source observed but tests not found, documentation/path signal only, or not observed. These are discovery labels, not capability certification.

## Ceiling model

- Near-term: a plausible extension grounded in the current repository.
- Extended: requires architecture or protocol review.
- Frontier: a research proposal with explicit baselines, safety review and falsifiable validation.

The scan is read-only. It does not call models, fetch external datasets, execute project code, or claim scientific validity. "Not observed" means not found in this bounded scan, not proven absent.

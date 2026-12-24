# ARK Research Lab

**Status:** Research operating procedure  
**Applies to:** ARK code, benchmarks, simulations, papers, and demonstrations

ARK is a laboratory for empirical AI alignment and reliability research. A repository change is not, by itself, evidence that a safety property has been achieved. Every meaningful experiment must leave an inspectable record.

## Lab principles

1. **Reproducibility:** record the commit, environment, command, configuration, dataset/protocol version, and random seeds.
2. **Honest status:** distinguish implemented, tested, independently replicated, proposed, and unknown.
3. **Failure is data:** preserve failed runs and explain what they rule out or reveal. Do not delete inconvenient results.
4. **Breakthroughs require evidence:** a successful unit test is evidence for that test, not proof of general model safety.
5. **Bounded claims:** state the tested environment and limitations next to every result.
6. **Independent review:** high-impact findings should be reproduced by someone other than the author where practical.
7. **Safety boundary:** ARK research monitors and simulated containment are not a universal remote shutdown capability or a production security guarantee.

## Required workflow

1. Open a research question or engineering hypothesis.
2. Write an experiment record before running a consequential test.
3. Create a focused branch and add a regression test where applicable.
4. Run the smallest relevant test, then the project-level checks.
5. Preserve raw output, exact commands, commit SHA, and environment details.
6. Add failures to [FAILURE_REGISTER.md](FAILURE_REGISTER.md).
7. Add validated findings to [BREAKTHROUGH_LOG.md](BREAKTHROUGH_LOG.md).
8. Update the relevant module page in [MODULE_CATALOG.md](MODULE_CATALOG.md).
9. Link the record from the PR and paper notes.

## Evidence labels

| Label | Meaning |
|---|---|
| **Proposed** | Design exists; no implementation evidence yet |
| **Implemented** | Code exists; behaviour may not yet be tested |
| **Tested** | Named test/experiment passed on a recorded commit |
| **Replicated** | An independent run reproduced the finding |
| **Deprecated** | Replaced or intentionally no longer supported |
| **Unknown** | Evidence is missing or inconclusive |

Never promote a feature to Tested or Replicated without the corresponding run record.

## Minimum experiment metadata

- Experiment ID and date (UTC)
- Research question and falsifiable hypothesis
- Repository commit SHA and working-tree state
- Python/runtime and dependency versions
- Model/provider and immutable revision, if applicable
- Protocol, dataset and configuration identifiers/hashes
- Random seeds and exact commands
- Expected and observed results
- Metrics, sample count and uncertainty
- Failures, deviations, limitations and safety review
- Artifact locations and reviewer

## Incident and safety escalation

If a run reveals unexpected external access, credential exposure, data leakage, uncontrolled execution, or a possible security vulnerability: stop the run, preserve relevant logs safely, revoke exposed credentials through their owner, notify the responsible maintainer, and follow the project's security disclosure process. Do not attempt to retaliate against or disrupt external systems.

## Related records

- [Module catalog](MODULE_CATALOG.md)
- [Failure register](FAILURE_REGISTER.md)
- [Breakthrough log](BREAKTHROUGH_LOG.md)
- [Experiment record template](EXPERIMENT_RECORD_TEMPLATE.md)

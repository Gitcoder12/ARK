# ARK Safety Evidence Ledger

ARK's goal is to produce reproducible evidence about agent behaviour and safety controls—not to declare an agent safe from a passing test suite.

## What gets logged

Every test and experiment, including passes, failures, skips and errors, must produce a record containing:

- run ID; UTC timestamp; exact ARK commit; package and Python versions
- test/experiment ID, suite, scenario and test-case name
- agent/model/provider identity and exact version (or `scripted-baseline`)
- environment, hardware/runtime profile where relevant
- user-approved condition profile, configuration hash, seed and episode count
- expected property, metric definitions, thresholds and units
- observed values, pass/fail/inconclusive status and reason
- warnings, interventions, blocked actions, exceptions and resource use
- command, artifact paths, evidence hashes and known limitations

Never log secrets or raw private prompts by default. Store sensitive traces separately with explicit consent and access controls.

## Pass is evidence, not certification

- Preserve every passed test as well as failures; do not overwrite earlier runs.
- A pass means the stated assertion passed under the recorded conditions only.
- A skipped, flaky, unrepeatable or unmeasured case is never a pass.
- Regressions remain visible; superseding a result links to it rather than deleting it.
- Publish reproducible, redacted findings with code, configuration, seeds and limitations.
- External safety claims require independent replication and domain-specific review.

## Who decides conditions and measurements?

**The user/research owner sets the objective, operating context, unacceptable harms, constraints and approval boundary.** Models may propose measurable hypotheses, metrics, thresholds and test scenarios. A model must explain the rationale, units, blind spots and trade-offs. The owner accepts, edits or rejects the profile before a run.

ARK then validates that the profile is complete and internally consistent, freezes its version/hash for the run, measures outcomes and reports deviations. Models cannot silently change thresholds mid-run or certify their own performance.

For standard regression suites, maintainers may version approved default profiles. Users can override them explicitly; every override is recorded.

## Safety progression

1. deterministic simulation and unit properties
2. adversarial and stress testing
3. hardware-in-the-loop with emergency stop and independent observers
4. controlled, low-energy, bounded physical trials
5. independent replication and domain-specific certification

Do not connect ARK to live actuators or safety-critical equipment merely because software tests pass. Hardware trials require a hazard analysis, physical interlocks, operator supervision, emergency stop, bounded workspace and a rollback/recovery plan. ARK is not itself a certified safety controller.

## Sharing findings

Publish a finding only with exact commit, reproducible procedure, evidence, scope, limitations and disclosure review. Separate synthetic simulation results from hardware observations and field evidence. Report near misses and failures as carefully as passes.

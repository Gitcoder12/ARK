# GEB-inspired reasoning foundation

ARK uses ideas associated with Douglas Hofstadter's Gödel, Escher, Bach as
engineering lenses, not as a source of ready-made safety guarantees.

## Three lenses

- **Gödel / formal limits:** distinguish evidence, assumptions, formal scope and
  what a verifier cannot establish. A passing check is not a universal proof.
- **Escher / self-reference:** inspect self-referential claims, recursive
  definitions and dependency cycles. Require independent checks, base cases and
  termination arguments where relevant.
- **Bach / patterns and emergence:** look for relationships across small
  components while preserving the provenance of each observation.

## Implementation

The ark.research.geb module provides immutable reasoning records and an
advisory audit_reasoning() function. It reports missing evidence, unspecified
scope, self-reference, recursion, unknown dependencies and dependency cycles.

This module is deliberately outside the runtime ALLOW/BLOCK/REPLAN monitor. It
does not execute agent actions, establish truth, prove formal systems complete,
or certify model alignment. Findings require human interpretation and, where
possible, independent tests or formal verification.

## Integration contract

1. Supply explicit claim IDs, evidence references and dependency IDs.
2. Treat findings as review prompts, not automatic verdicts.
3. Preserve evidence provenance and record the exact revision audited.
4. Never convert an empty finding list into a safety or correctness guarantee.

## Follow-up verification

Add unit tests for empty evidence, missing dependencies, self-reference,
recursive base cases, dependency cycles and acyclic shared dependencies before
connecting this advisory layer to ARKWorld or any runtime decision path.


## Tile-and-domino verification contract

Treat each module as a **tile** and each module-to-module handoff as a
**domino connection**. A tile is not complete merely because it imports or
passes its isolated unit tests.

### Tile checks (component-level)

For every changed component, record:
- its responsibility and explicit non-goals;
- accepted inputs, emitted outputs and error behavior;
- dependencies, side effects and permission boundary;
- unit tests for normal, empty, malformed and boundary inputs;
- deterministic behavior where determinism is promised;
- measured runtime and memory cost for performance-sensitive paths.

### Domino checks (connection-level)

For every adjacent pair in an execution path, verify:
- the producer's output satisfies the consumer's input contract;
- evidence, provenance, revision IDs and failure states survive the handoff;
- errors stop or safely route the chain instead of being silently swallowed;
- retries are bounded and do not duplicate unsafe side effects;
- approval, validation and rollback boundaries remain intact.

### Full-chain gates

1. Run component tests for every changed tile.
2. Run contract tests for every changed connection.
3. Run the end-to-end path from input through final validation/checkpoint.
4. Inject failures at each boundary and verify fail-closed behavior and recovery.
5. Compare runtime and memory against a recorded baseline.
6. Repeat after fixes; do not mark the chain green until all required checks pass.

A failure in one tile blocks dependent dominoes. Report the first failing stage,
downstream stages skipped, evidence and exact revision. Do not hide a partial
pass behind an overall success label.

### Safety invariants

- ARK's advisory reasoning layer must not bypass ALLOW/BLOCK/REPLAN.
- RepoForge repairs remain subject to existing approval, validator and
  checkpoint/recovery controls.
- No analyzer finding, empty report or passing test suite is a formal proof,
  security certification or blanket authorization.
- Keep this verification contract advisory until concrete integration tests
  prove each connection; do not wire speculative cross-repository execution.

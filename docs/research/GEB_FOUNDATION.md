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

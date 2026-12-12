# Memory and Model Routing Architecture

Status: implementation plan, not runtime capability. This document defines the next bounded implementation slice.

## Goals

ARK needs durable, inspectable research memory without confusing remembered observations with ground truth or permission. ARK also needs explicit model selection for external adapters, with the exact model recorded in every run.

## Memory layers

1. Working memory: bounded, per-run context; discarded at run end unless explicitly promoted.
2. Episodic memory: append-only run/event records (run ID, timestamp, agent, model/provider, configuration hash, seed, observation/action/result, metrics).
3. Semantic memory: derived facts with source event IDs, confidence, scope, created/updated timestamps and expiry/review status.
4. Procedural memory: versioned workflows and experiment recipes; never executable merely because they were recalled.
5. Safety memory: hazards, policy outcomes and failed checks; advisory evidence only. Current policy and live checks always take precedence.
6. Relationship memory: typed links between agents, models, tools, modules and runs.
7. Performance memory: measured latency, token use, resource use, reliability and evaluation outcomes.

## Trust and lifecycle

Every record carries: id, kind, schema_version, created_at, source, source_run_id, scope, confidence, integrity_hash and trust_state. Imported or model-generated content starts untrusted. No memory record can grant permissions, bypass monitors, change policy, or authorize an action. Conflicts remain visible; do not silently overwrite. Promotion from episodic to semantic requires explicit validation and provenance. Support retention limits, export and deletion.

## Persistence

Introduce a storage interface with a SQLite implementation for local durable records and an in-memory implementation for tests. Use transactions, schema migrations, bounded payload sizes and parameterized queries. Keep working memory separate from durable stores. Never persist secrets, raw credentials or unrestricted prompt dumps.

## Model registry and selection

Add a provider-neutral Model Registry. Each entry records provider, model ID, display name, capabilities (text, vision, tools, structured output), context limits when known, availability, adapter, and verification timestamp. Secrets remain in environment variables or a secret manager, never in registry files.

Selection precedence:
1. Explicit per-run model override.
2. Project/task policy selection.
3. Configured default.
4. Fail with an actionable error; never silently substitute a different model.

Provide named profiles (for example: fast, balanced, strongest, local-only) but resolve each profile to a concrete provider + model ID before execution. Record the resolved ID and adapter version in run metadata. Model updates are opt-in: discover -> compare capabilities -> run evaluation suite -> human approve -> activate. Do not auto-upgrade pinned production/research configurations.

## ARK-specific constraints

- The existing AgentMemory buffer remains the bounded episode-level experiment primitive.
- Add persistence through an adapter; do not make benchmark outcomes depend on hidden historical state.
- Benchmark runs must declare whether memory is disabled, ephemeral or persisted.
- Memory corruption/injection experiments must remain reproducible from seed and recorded perturbation.
- Model adapters must be explicit; scripted agents must never be reported as frontier-model evaluations.

## First implementation sequence

A. Define typed record and storage contracts + migration tests.
B. Add SQLite event store and query/export/delete commands.
C. Add model registry, explicit selector and capability validation.
D. Add evaluation-gated model update workflow.
E. Add integration tests proving memory cannot override current policy or monitor decisions.

## Acceptance criteria

- Restart preserves durable events; working memory does not leak across runs.
- Every recalled fact exposes provenance and trust state.
- Corrupt, oversized and malformed records fail closed.
- Model choice is deterministic and logged.
- Unknown model IDs and unsupported capabilities fail before execution.
- No automatic model substitution or update.

# RepoForge Universal Box Integration

The shared, versioned ARK × RepoForge handoff contract now lives in
[`integrations/ark-x-repoforge/`](../integrations/ark-x-repoforge/). Keep integration
schemas, protocol notes, fixtures, and compatibility material in that folder in both
repositories.

## Responsibility split

- **RepoForge:** cross-repository inventory, model/provider catalogue, favourites,
  task-to-model matching, isolated repair workspaces, diff generation, validation
  orchestration, and draft PRs.
- **ARK:** model and agent evaluation, stress-test evidence, reliability classifications,
  governance constraints, and research provenance.

ARK's existing Models Box remains the source of its own local Ollama audit evidence.
A model's presence in RepoForge's provider catalogue must never create an ARK verdict.

## Box implementation boundaries

RepoForge's Repos Box provides bounded GitHub repository discovery with canonical
identity, provenance, pagination/partial-result reporting, and metadata-only persistence.
Its Models Box combines public catalog discovery, model routing, explicit failover,
and benchmark-gated selection. Discovery never activates a model or establishes trust.

ARK's Models Box currently audits local Ollama models against its seven-condition,
two-monitor evaluation matrix and retains evidence-backed classifications. It does not
yet run hosted-provider audits. ARK remains the independent evaluator; RepoForge's
catalogue metadata is not an ARK verdict.

## Shared record contract

The current v0.1 manifest schema is
[`repair-manifest.schema.json`](../integrations/ark-x-repoforge/repair-manifest.schema.json).
It binds repository identity and base commit, isolated repair branch/workspace, approved
paths, candidate model and prompt/config hashes, validation evidence, ARK evaluation
evidence, and safety assertions. Unknown values remain unknown, not inferred.

## Non-negotiable target protection

ARK is an evaluator, not a repository mutator. Any repair request delegated to RepoForge
must use a newly created `repoforge/repair/<task>` branch in an isolated clone or fork.
The target's original/default branch is read-only. No direct commits, force pushes,
resets, cleans, or automatic merges are permitted. Human review is required before PR
merge. ARK must retain the exact model version and evidence used for each recommendation.

## Evidence boundary

A model can be catalogued without being installed, reachable, tested, or approved.
ARK may label a model only from completed audit records with exact configuration,
seed, condition coverage, and limitations. Missing evidence stays explicitly unknown.

## Implementation status

The shared folder and JSON Schema define the contract foundation only. A live API,
automatic manifest exchange, sandbox orchestration, and end-to-end bridge are not yet
implemented. Both repositories must pass their contract tests against the same schema
before the integration is considered synchronized or operational.

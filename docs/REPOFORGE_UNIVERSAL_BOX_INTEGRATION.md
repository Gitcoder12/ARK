# RepoForge Universal Box Integration

## Responsibility split

- **RepoForge:** cross-repository inventory, model/provider catalogue, favourites,
  task-to-model matching, isolated repair workspaces, diff generation, and draft PRs.
- **ARK:** model and agent evaluation, stress-test evidence, reliability classifications,
  governance constraints, and research provenance.

ARK's existing Models Box remains the source of its own local Ollama audit evidence.
A model's presence in RepoForge's provider catalogue must never create an ARK verdict.

## Shared record contract

A model record should include `provider`, `model_id`, `display_name`, `modalities`,
`context_length`, `discovery_source`, `discovered_at`, `availability_status`,
and `evidence_refs`. Unknown values remain null/unknown, not inferred.

A repository record should include `canonical_url`, `owner`, `name`,
`default_branch`, `fork_parent`, `visibility`, `languages`, `indexed_commit`,
`discovery_source`, and `last_seen_at`.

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

## Planned handoff

RepoForge emits an immutable repair manifest containing repository identity, base SHA,
repair branch, candidate model IDs, approval paths, diff hash, validation outputs, and
draft PR URL. ARK can attach evaluation evidence to that manifest; it cannot mutate the
target repository or promote an untested model.

# ARK ↔ RepoForge integration

ARK and RepoForge remain separately installable projects. Integration is through
a versioned, JSON-compatible hand-off contract; neither project imports the
other project's private modules.

## First integration boundary

- ARK creates a deterministic campaign with `ark.arsenal.build_campaign()`.
- `ark.integrations.repoforge.to_repoforge_request()` serializes the plan.
- A caller transports the request to RepoForge (file, pipe, or a future
  authenticated service adapter).
- RepoForge validates the contract and evaluates only explicitly supplied
  synthetic fixtures.
- Results carry the original request ID and contract version for correlation.

## Safety and compatibility

- Contract: `ark-repoforge`, version `1.0`.
- This adapter is serialization only: no network, shell, repository mutation,
  or agent launch.
- Requests are plan-only and synthetic-fixture scoped.
- The contract is the public boundary. Do not import the other repository's
  internal Python classes.
- Future contract changes must be additive within a version or introduced as a
  new version with compatibility tests.

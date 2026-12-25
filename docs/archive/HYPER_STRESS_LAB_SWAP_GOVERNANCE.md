# ARK Swap Governance

ARK's `SwapPolicy` is the governance gate for a resource replacement proposed
by an external orchestrator such as RepoForge.

## Required gates

- Resource category must be allowlisted (`model`, `worker`, `indexer`,
  `service`, or `storage` by default).
- Source and replacement identifiers must differ.
- Explicit authorization must be present; missing authorization returns REVIEW.
- Compatibility must be verified by the orchestrator before ALLOW.
- An active shutdown order always blocks the swap.
- Every decision is written to a bounded in-memory audit list.

## Use with RepoForge

Keep the two packages independently installable. Pass ARK's decision as
RepoForge's `authorize` callback:

```python
from ark.governance.swap_policy import SwapDecision, SwapPolicy

governance = SwapPolicy()

def authorize_swap(request):
    decision = governance.evaluate(
        resource_id=request.resource_id,
        category="model",
        source_id=request.source.name,
        replacement_id=request.replacement.name,
        authorized=human_approval(request),
        compatibility_verified=check_compatibility(request),
        shutdown_requested=shutdown_is_active(),
    )
    return decision.decision is SwapDecision.ALLOW

result = swap_engine.swap(
    "model-provider",
    standby_provider,
    compatible=check_compatibility_pair,
    authorize=authorize_swap,
    activate=activate_provider,
    healthy=provider_health_check,
    rollback=rollback_provider,
)
```

ARK makes the authorization decision; RepoForge coordinates the swap. Neither
package assumes that a replacement is safe merely because it is available.

## Scope

This is a research governance control, not proof of general alignment or
production safety. The audit log is in-memory. Human approval and compatibility
checks must be implemented by the host application.

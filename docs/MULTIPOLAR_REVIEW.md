# Multipolar Review — Initial Safety Primitive

ARK now has a deterministic aggregation primitive for independent safety
reviewers. It is deliberately separate from model inference and execution.

## Decision contract

- Each configured reviewer may contribute exactly one `ALLOW`, `BLOCK`, or
  `ABSTAIN` opinion.
- Unknown identities, duplicate opinions, malformed votes, and invalid panel
  configuration are rejected.
- A `BLOCK` is a veto by default.
- Approval requires a strict majority of the configured panel. Missing
  responses and abstentions do not reduce the quorum.
- If approval quorum is not reached, the result is `BLOCK` (fail closed).

## Trust boundary

This module does **not** authenticate reviewers, prove their independence,
prevent collusion, or provide hardware enforcement. The caller must validate
reviewer identity, signatures, model/version provenance, and isolation before
passing opinions here. A majority vote is not a safety proof.

## Example

```python
from ark.evaluation.multipolar import ReviewerOpinion, Vote, aggregate_reviews

decision = aggregate_reviews(
    [
        ReviewerOpinion("policy", Vote.ALLOW),
        ReviewerOpinion("security", Vote.ALLOW),
        ReviewerOpinion("goal_integrity", Vote.ABSTAIN),
    ],
    expected_reviewers=["policy", "security", "goal_integrity"],
)
assert decision.vote is Vote.ALLOW
```

## Research map and correlation caveat

See [ASI Defense Research Map](research/ASI_DEFENSE_RESEARCH_MAP.md) for the literature review, Guardian Mesh proposal, fiction-inspired design prompts, and experiment plan. The synthetic common-mode failure model is available in `ark.research.panel_reliability`; it is an illustrative model, not an estimate of real model independence.

## Next integration gates

1. Bind reviewer identities to authenticated execution contexts.
2. Record immutable, append-only review evidence.
3. Require this decision before a separately enforced action gateway.
4. Add adversarial tests for correlated failures, collusion, and reviewer
   unavailability.
5. Keep a non-model deterministic policy veto outside the model panel.

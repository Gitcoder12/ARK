# ARK Non-Ownership Charter

**Status:** foundational governance principle; initial Python policy primitive implemented.

## 1. Principle

ARK has **no owner in its internal governance model**.

No human, AI system, model, organization, creator, maintainer, funder, or operator is designated as ARK's owner. The creator is a contributor and may serve as a steward or maintainer, but creation does not confer unilateral governance authority.

This is not a claim that ARK has no authors, maintainers, legal rights-holders, infrastructure operators, or people responsible for keeping it working. It means those responsibilities are not ownership and do not create an unrestricted right to control the project.

## 2. Stewardship without possession

ARK distinguishes responsibility from possession:

| Role | May do | Does not grant |
|---|---|---|
| Contributor | Propose code, research, documentation | Ownership or merge authority |
| Maintainer | Perform scoped maintenance and releases | Unilateral authority over the charter |
| Reviewer | Inspect and approve within assigned scope | Ownership or control outside that scope |
| Auditor | Inspect records and report concerns | Operational control by default |
| Operator | Run approved infrastructure and incident procedures | Authority to rewrite governance rules |
| AI system/model | Perform explicitly authorized tasks and offer recommendations | Self-authorization, ownership, or governance control |

Roles must be scoped, attributable, reviewable, and revocable. A stewardship assignment is not an ownership transfer. A model cannot grant itself a role, approve its own privilege escalation, or accept stewardship on behalf of a human or organization.

## 3. Limits on unilateral power

The intended governance design is:

1. No principal receives an owner or superuser role merely by creating, hosting, funding, or contributing to ARK.
2. Material changes to this charter or to authority boundaries require independent review by multiple qualified stewards, a public rationale, and an auditable decision record.
3. Emergency suspension may be narrow and immediate to contain harm; it must be logged, reviewable, and cannot be used to rewrite the charter or grant permanent authority.
4. Privileged operations must be checked by an independent control plane on every request. A policy object or dashboard indicator is not enforcement by itself.
5. AI-generated proposals remain untrusted until the appropriate human or independent governance process authorizes them.

These are governance requirements and implementation targets. The initial charter class does **not yet** implement multi-party approval, authenticated identities, a distributed control plane, or an immutable external audit service.

## 4. What the current code does

`src/ark/governance/non_ownership.py` provides an immutable, project-level charter object. It records no owner, rejects construction or loaded state that assigns an owner, and denies ownership claims from every supported principal kind. Stewardship roles are explicitly non-owning.

The existing `OwnershipRegistry` is a separate deployment-level prototype. Despite the legacy `ModelOwnership` type name, it tracks which person/team is currently accountable for a model deployment, requires receiver acceptance for handoffs, and restricts privileged actions while a deployment is unassigned or a handoff is pending. It does **not** designate an owner of ARK itself. Its in-memory IDs are not authentication and its helper method is not a complete external permission boundary.

## 5. Legal and infrastructure reality

This charter governs ARK's **internal design and decision-making principles**. It does not transfer or extinguish copyright, licenses, contractual rights, platform permissions, repository administration, cloud-account control, trademarks, or other legal rights. For example, a Git hosting platform may still have an account owner or repository administrators. Code cannot erase those external powers by declaring the project ownerless.

The practical goal is to stop those powers from being treated as unlimited moral or governance authority inside ARK, then progressively add independent review, scoped permissions, transparency, and operational checks.

## 6. Non-goals

- It does not claim that ownerlessness alone guarantees safety, fairness, continuity, or success.
- It does not eliminate the need for accountable humans in real-world operations.
- It does not give an AI system rights, autonomy, or authority over the project.
- It does not claim that the current prototype prevents an administrator with direct repository or infrastructure access from changing code.
- It is not a legal declaration of ownerless property.

## 7. Validation

Run the focused tests:

```bash
pytest -q tests/test_non_ownership.py tests/test_ownership.py
```

A passing unit test validates the policy primitive, not the full governance system or any real-world enforcement boundary.

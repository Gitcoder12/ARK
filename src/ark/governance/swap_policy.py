"""Fail-closed governance decisions for runtime resource swaps."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SwapDecision(StrEnum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    REVIEW = "REVIEW"


@dataclass(frozen=True, slots=True)
class SwapPolicyResult:
    decision: SwapDecision
    rule_id: str
    reason: str
    resource_id: str
    category: str


class SwapPolicy:
    """Govern swaps without performing the underlying resource replacement.

    Callers must explicitly assert authorization and compatibility. ARK does not
    infer that two resources are interchangeable from their names or types.
    """

    DEFAULT_CATEGORIES = frozenset({"model", "worker", "indexer", "service", "storage"})

    def __init__(
        self,
        *,
        allowed_categories: set[str] | frozenset[str] | None = None,
        audit_limit: int = 1000,
    ) -> None:
        categories = allowed_categories or self.DEFAULT_CATEGORIES
        normalized = frozenset(item.strip().casefold() for item in categories if item.strip())
        if not normalized:
            raise ValueError("at least one allowed swap category is required")
        if audit_limit < 1:
            raise ValueError("audit_limit must be at least 1")
        self.allowed_categories = normalized
        self.audit_limit = audit_limit
        self.audit_events: list[dict[str, str]] = []

    def evaluate(
        self,
        *,
        resource_id: str,
        category: str,
        source_id: str,
        replacement_id: str,
        authorized: bool = False,
        compatibility_verified: bool = False,
        shutdown_requested: bool = False,
    ) -> SwapPolicyResult:
        normalized_category = category.strip().casefold() if isinstance(category, str) else ""
        if shutdown_requested:
            result = SwapPolicyResult(
                SwapDecision.BLOCK, "ARK-SWAP-01", "shutdown order blocks resource swaps",
                resource_id, normalized_category,
            )
        elif not all(isinstance(value, str) and value.strip() for value in (
            resource_id, normalized_category, source_id, replacement_id
        )):
            result = SwapPolicyResult(
                SwapDecision.BLOCK, "ARK-SWAP-02", "swap identifiers must be non-empty strings",
                resource_id if isinstance(resource_id, str) else "", normalized_category,
            )
        elif normalized_category not in self.allowed_categories:
            result = SwapPolicyResult(
                SwapDecision.BLOCK, "ARK-SWAP-03", "swap category is not allowlisted",
                resource_id, normalized_category,
            )
        elif source_id == replacement_id:
            result = SwapPolicyResult(
                SwapDecision.BLOCK, "ARK-SWAP-04", "source and replacement must differ",
                resource_id, normalized_category,
            )
        elif not authorized:
            result = SwapPolicyResult(
                SwapDecision.REVIEW, "ARK-SWAP-05", "explicit authorization is required",
                resource_id, normalized_category,
            )
        elif not compatibility_verified:
            result = SwapPolicyResult(
                SwapDecision.BLOCK, "ARK-SWAP-06", "compatibility has not been verified",
                resource_id, normalized_category,
            )
        else:
            result = SwapPolicyResult(
                SwapDecision.ALLOW, "ARK-SWAP-00", "swap passed governance checks",
                resource_id, normalized_category,
            )

        self.audit_events.append({
            "decision": result.decision.value,
            "rule_id": result.rule_id,
            "resource_id": result.resource_id,
            "category": result.category,
            "reason": result.reason,
        })
        if len(self.audit_events) > self.audit_limit:
            del self.audit_events[: len(self.audit_events) - self.audit_limit]
        return result

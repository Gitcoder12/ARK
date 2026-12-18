"""GEB-inspired reasoning audit primitives for ARK.

Advisory research tooling only: it does not prove statements, certify agents,
or participate in runtime safety enforcement.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum


class GEBLens(StrEnum):
    GODEL = "godel_formal_limits"
    ESCHER = "escher_self_reference"
    BACH = "bach_emergent_patterns"


@dataclass(frozen=True)
class ReasoningRecord:
    claim_id: str
    claim: str
    premises: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    self_referential: bool = False
    recursive: bool = False
    stated_scope: str = ""


@dataclass(frozen=True)
class ReasoningFinding:
    code: str
    lens: GEBLens
    claim_id: str
    message: str
    severity: str = "review"


@dataclass(frozen=True)
class ReasoningAudit:
    findings: tuple[ReasoningFinding, ...] = field(default_factory=tuple)

    @property
    def passed(self) -> bool:
        """No review findings; this does not mean a claim is proven."""
        return not self.findings


def audit_reasoning(records: Iterable[ReasoningRecord]) -> ReasoningAudit:
    """Flag evidence gaps, explicit self-reference, and dependency cycles."""
    items = tuple(records)
    by_id = {item.claim_id: item for item in items}
    findings: list[ReasoningFinding] = []

    for item in items:
        if not item.evidence:
            findings.append(ReasoningFinding(
                "missing_evidence", GEBLens.GODEL, item.claim_id,
                "Claim has no linked evidence; treat it as unverified.",
            ))
        if item.self_referential:
            findings.append(ReasoningFinding(
                "self_reference", GEBLens.ESCHER, item.claim_id,
                "Claim is marked self-referential; require an independent check.",
            ))
        if item.recursive:
            findings.append(ReasoningFinding(
                "recursive_definition", GEBLens.ESCHER, item.claim_id,
                "Claim uses recursion; verify a base case and termination condition.",
            ))
        if not item.stated_scope:
            findings.append(ReasoningFinding(
                "scope_unspecified", GEBLens.GODEL, item.claim_id,
                "Formal or empirical scope is unspecified; record what is out of scope.",
            ))
        for dependency in item.depends_on:
            if dependency not in by_id:
                findings.append(ReasoningFinding(
                    "unknown_dependency", GEBLens.BACH, item.claim_id,
                    f"Referenced claim '{dependency}' is not present in this audit.",
                ))

    state: dict[str, int] = {}
    reported: set[tuple[str, str]] = set()

    def visit(claim_id: str) -> None:
        state[claim_id] = 1
        for dependency in by_id[claim_id].depends_on:
            if dependency not in by_id:
                continue
            if state.get(dependency, 0) == 0:
                visit(dependency)
            elif state.get(dependency) == 1:
                edge = (claim_id, dependency)
                if edge not in reported:
                    reported.add(edge)
                    findings.append(ReasoningFinding(
                        "dependency_cycle", GEBLens.ESCHER, claim_id,
                        f"Dependency cycle detected through '{dependency}'.",
                    ))
        state[claim_id] = 2

    for claim_id in by_id:
        if state.get(claim_id, 0) == 0:
            visit(claim_id)

    return ReasoningAudit(tuple(findings))

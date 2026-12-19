"""Evidence-grounded pattern analysis across ARK research domains.

The analyzer never infers scientific contradiction from similar wording. Researchers
supply bounded claims and typed relations; ARK checks provenance, cross-domain links,
unconnected claims, and unresolved questions without promoting hypotheses to facts.
"""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Literal, Mapping

RelationType = Literal["supports", "contradicts", "depends_on", "extends", "replicates"]
RELATION_TYPES = frozenset({"supports", "contradicts", "depends_on", "extends", "replicates"})
CLAIM_STATUSES = frozenset({"observed", "interpretation", "hypothesis", "open_question"})


class PatternAnalysisError(ValueError):
    """Raised when an evidence graph contains invalid or ambiguous references."""


@dataclass(frozen=True)
class ResearchClaim:
    claim_id: str
    statement: str
    concept: str
    domain: str
    source_ids: tuple[str, ...]
    evidence_kind: str
    status: Literal["observed", "interpretation", "hypothesis", "open_question"] = "hypothesis"


@dataclass(frozen=True)
class ResearchRelation:
    source_claim: str
    target_claim: str
    relation: RelationType
    rationale: str
    reviewer: str = ""


@dataclass(frozen=True)
class ResearchPattern:
    pattern_type: str
    concept: str
    claim_ids: tuple[str, ...]
    domains: tuple[str, ...]
    summary: str
    requires_review: bool = True


@dataclass(frozen=True)
class PatternReport:
    claim_count: int
    relation_count: int
    patterns: tuple[ResearchPattern, ...]
    unconnected_claim_ids: tuple[str, ...]
    unresolved_questions: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "claim_count": self.claim_count,
            "relation_count": self.relation_count,
            "patterns": [asdict(pattern) for pattern in self.patterns],
            "unconnected_claim_ids": list(self.unconnected_claim_ids),
            "unresolved_questions": list(self.unresolved_questions),
            "epistemic_policy": (
                "Patterns are review candidates, not discoveries. Contradictions require "
                "explicit researcher-authored contradicts relations and independent review."
            ),
        }


class ResearchPatternAnalyzer:
    """Find cross-domain structure in a researcher-curated, source-backed claim graph."""

    def __init__(self, source_ids: Iterable[str]) -> None:
        self._source_ids = frozenset(source_ids)
        if not self._source_ids:
            raise PatternAnalysisError("at least one catalog source is required")

    @classmethod
    def from_catalog(cls, catalog: Mapping[str, object]) -> "ResearchPatternAnalyzer":
        """Build a provenance validator from ARK's research-library data."""
        papers = catalog.get("papers")
        if not isinstance(papers, list) or not papers:
            raise PatternAnalysisError("research catalog must contain a non-empty papers list")
        source_ids: list[str] = []
        for index, paper in enumerate(papers):
            if not isinstance(paper, Mapping):
                raise PatternAnalysisError(f"catalog paper at index {index} must be an object")
            source_id = paper.get("id")
            if not isinstance(source_id, str) or not source_id.strip():
                raise PatternAnalysisError(f"catalog paper at index {index} needs a non-empty id")
            source_ids.append(source_id.strip())
        if len(source_ids) != len(set(source_ids)):
            raise PatternAnalysisError("research catalog contains duplicate paper ids")
        return cls(source_ids)

    @classmethod
    def from_catalog_file(cls, path: str | Path) -> "ResearchPatternAnalyzer":
        """Load source identifiers from a JSON research catalog."""
        try:
            with Path(path).open("r", encoding="utf-8") as handle:
                catalog = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise PatternAnalysisError(f"could not load research catalog: {exc}") from exc
        if not isinstance(catalog, Mapping):
            raise PatternAnalysisError("research catalog root must be an object")
        return cls.from_catalog(catalog)

    @staticmethod
    def _validate_claim(claim: ResearchClaim) -> None:
        for field in ("claim_id", "statement", "concept", "domain", "evidence_kind"):
            value = getattr(claim, field)
            if not isinstance(value, str) or not value.strip():
                raise PatternAnalysisError(f"{field} must be a non-empty string")
        if not isinstance(claim.status, str) or claim.status not in CLAIM_STATUSES:
            raise PatternAnalysisError(f"claim {claim.claim_id!r} has an invalid evidence status")
        if not isinstance(claim.source_ids, (tuple, list)) or not claim.source_ids or any(
            not isinstance(source_id, str) or not source_id.strip()
            for source_id in claim.source_ids
        ):
            raise PatternAnalysisError(f"claim {claim.claim_id!r} needs valid source attribution")
        if len(claim.source_ids) != len(set(claim.source_ids)):
            raise PatternAnalysisError(f"claim {claim.claim_id!r} repeats a source id")

    def analyze(
        self,
        claims: Iterable[ResearchClaim],
        relations: Iterable[ResearchRelation] = (),
    ) -> PatternReport:
        claim_list = tuple(claims)
        by_id: dict[str, ResearchClaim] = {}
        for claim in claim_list:
            self._validate_claim(claim)
            if claim.claim_id in by_id:
                raise PatternAnalysisError(f"duplicate claim id: {claim.claim_id}")
            unknown = set(claim.source_ids) - self._source_ids
            if unknown:
                raise PatternAnalysisError(
                    f"claim {claim.claim_id!r} references unknown sources: {sorted(unknown)}"
                )
            by_id[claim.claim_id] = claim

        relation_list = tuple(relations)
        linked: set[str] = set()
        patterns: list[ResearchPattern] = []
        seen_relations: set[tuple[str, str, str]] = set()
        for relation in relation_list:
            if (
                not isinstance(relation.source_claim, str)
                or not isinstance(relation.target_claim, str)
                or relation.source_claim not in by_id
                or relation.target_claim not in by_id
            ):
                raise PatternAnalysisError("relation references an unknown claim")
            if relation.source_claim == relation.target_claim:
                raise PatternAnalysisError("self-relations are not allowed")
            if not isinstance(relation.relation, str) or relation.relation not in RELATION_TYPES:
                raise PatternAnalysisError(f"unsupported relation type: {relation.relation}")
            if not isinstance(relation.rationale, str) or not relation.rationale.strip():
                raise PatternAnalysisError("every relation needs an explicit rationale")
            key = (relation.source_claim, relation.target_claim, relation.relation)
            if key in seen_relations:
                raise PatternAnalysisError(f"duplicate relation: {key}")
            seen_relations.add(key)
            left, right = by_id[relation.source_claim], by_id[relation.target_claim]
            linked.update((left.claim_id, right.claim_id))
            if relation.relation in {"contradicts", "depends_on", "replicates", "extends"}:
                kind = {
                    "contradicts": "explicit_contradiction_candidate",
                    "depends_on": "hidden_dependency_candidate",
                    "replicates": "replication_link",
                    "extends": "research_extension",
                }[relation.relation]
                patterns.append(ResearchPattern(
                    pattern_type=kind,
                    concept=left.concept,
                    claim_ids=(left.claim_id, right.claim_id),
                    domains=tuple(sorted({left.domain, right.domain})),
                    summary=relation.rationale,
                ))

        by_concept: dict[str, list[ResearchClaim]] = defaultdict(list)
        for claim in claim_list:
            by_concept[claim.concept.casefold().strip()].append(claim)
        for concept, members in sorted(by_concept.items()):
            domains = tuple(sorted({member.domain for member in members}))
            if len(domains) > 1:
                ids = tuple(sorted(member.claim_id for member in members))
                patterns.append(ResearchPattern(
                    pattern_type="cross_domain_convergence",
                    concept=concept,
                    claim_ids=ids,
                    domains=domains,
                    summary=(
                        "Researcher-tagged claims share a concept across domains; "
                        "inspect whether methods, assumptions, and outcomes transfer."
                    ),
                ))

        unresolved = tuple(sorted(
            claim.claim_id for claim in claim_list if claim.status == "open_question"
        ))
        unconnected = tuple(sorted(set(by_id) - linked))
        patterns.sort(key=lambda item: (
            item.pattern_type, item.concept, item.claim_ids, item.domains
        ))
        return PatternReport(
            claim_count=len(claim_list),
            relation_count=len(relation_list),
            patterns=tuple(patterns),
            unconnected_claim_ids=unconnected,
            unresolved_questions=unresolved,
        )



def load_claim_graph(
    path: str | Path,
) -> tuple[tuple[ResearchClaim, ...], tuple[ResearchRelation, ...]]:
    """Load researcher-authored claims and relations from a JSON graph file."""
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise PatternAnalysisError(f"could not load claim graph: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise PatternAnalysisError("claim graph root must be an object")
    raw_claims, raw_relations = payload.get("claims"), payload.get("relations", [])
    if not isinstance(raw_claims, list) or not isinstance(raw_relations, list):
        raise PatternAnalysisError("claim graph requires claims and an optional relations list")
    claims: list[ResearchClaim] = []
    relations: list[ResearchRelation] = []
    try:
        for item in raw_claims:
            if not isinstance(item, Mapping):
                raise PatternAnalysisError("each claim must be an object")
            sources = item["source_ids"]
            if not isinstance(sources, list):
                raise PatternAnalysisError("claim source_ids must be a JSON list")
            claims.append(ResearchClaim(
                claim_id=item["claim_id"],
                statement=item["statement"],
                concept=item["concept"],
                domain=item["domain"],
                source_ids=tuple(sources),
                evidence_kind=item["evidence_kind"],
                status=item.get("status", "hypothesis"),
            ))
        for item in raw_relations:
            if not isinstance(item, Mapping):
                raise PatternAnalysisError("each relation must be an object")
            relations.append(ResearchRelation(
                source_claim=item["source_claim"],
                target_claim=item["target_claim"],
                relation=item["relation"],
                rationale=item["rationale"],
                reviewer=item.get("reviewer", ""),
            ))
    except KeyError as exc:
        raise PatternAnalysisError(f"claim graph is missing required field: {exc.args[0]}") from exc
    except TypeError as exc:
        raise PatternAnalysisError(f"claim graph contains invalid field types: {exc}") from exc
    return tuple(claims), tuple(relations)


def analyze_files(catalog_path: str | Path, graph_path: str | Path) -> PatternReport:
    """Analyze a claim graph against the source IDs in an ARK research catalog."""
    analyzer = ResearchPatternAnalyzer.from_catalog_file(catalog_path)
    claims, relations = load_claim_graph(graph_path)
    return analyzer.analyze(claims, relations)

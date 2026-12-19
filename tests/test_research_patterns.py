"""Tests for evidence-grounded research pattern analysis."""
from __future__ import annotations

from pathlib import Path

import pytest

from ark.research.patterns import (
    PatternAnalysisError,
    ResearchClaim,
    ResearchPatternAnalyzer,
    ResearchRelation,
)


@pytest.fixture
def analyzer() -> ResearchPatternAnalyzer:
    return ResearchPatternAnalyzer({"paper-a", "paper-b", "paper-c"})


def claim(
    claim_id: str,
    domain: str,
    *,
    concept: str = "oversight",
    status: str = "hypothesis",
    source: str = "paper-a",
) -> ResearchClaim:
    return ResearchClaim(
        claim_id=claim_id,
        statement=f"Bounded statement for {claim_id}",
        concept=concept,
        domain=domain,
        source_ids=(source,),
        evidence_kind="research_summary",
        status=status,  # type: ignore[arg-type]
    )


def test_detects_cross_domain_convergence_without_calling_it_a_discovery(analyzer):
    report = analyzer.analyze([
        claim("a", "interpretability"),
        claim("b", "security", source="paper-b"),
    ])
    pattern = next(p for p in report.patterns if p.pattern_type == "cross_domain_convergence")
    assert pattern.domains == ("interpretability", "security")
    assert pattern.requires_review
    assert "transfer" in pattern.summary


def test_explicit_contradiction_is_a_review_candidate(analyzer):
    report = analyzer.analyze(
        [claim("a", "alignment"), claim("b", "evaluation", source="paper-b")],
        [ResearchRelation("a", "b", "contradicts", "Claims use incompatible assumptions.")],
    )
    assert any(p.pattern_type == "explicit_contradiction_candidate" for p in report.patterns)


def test_tracks_dependencies_and_open_questions(analyzer):
    report = analyzer.analyze(
        [claim("a", "agents"), claim("b", "security", status="open_question", source="paper-b")],
        [ResearchRelation("a", "b", "depends_on", "B assumes A's monitor is trustworthy.")],
    )
    assert any(p.pattern_type == "hidden_dependency_candidate" for p in report.patterns)
    assert report.unresolved_questions == ("b",)
    assert report.unconnected_claim_ids == ()


def test_unconnected_claims_are_reported(analyzer):
    report = analyzer.analyze([claim("isolated", "robotics")])
    assert report.unconnected_claim_ids == ("isolated",)


def test_rejects_unknown_sources(analyzer):
    with pytest.raises(PatternAnalysisError, match="unknown sources"):
        analyzer.analyze([claim("a", "alignment", source="not-in-catalog")])


def test_rejects_unknown_relation_endpoints(analyzer):
    with pytest.raises(PatternAnalysisError, match="unknown claim"):
        analyzer.analyze(
            [claim("a", "alignment")],
            [ResearchRelation("a", "missing", "supports", "No target claim.")],
        )


def test_rejects_empty_rationale_and_duplicate_claims(analyzer):
    with pytest.raises(PatternAnalysisError, match="rationale"):
        analyzer.analyze(
            [claim("a", "alignment"), claim("b", "security", source="paper-b")],
            [ResearchRelation("a", "b", "supports", " ")],
        )
    with pytest.raises(PatternAnalysisError, match="duplicate claim"):
        analyzer.analyze([claim("a", "alignment"), claim("a", "security")])


def test_empty_graph_has_a_valid_empty_report(analyzer):
    report = analyzer.analyze([])
    assert report.claim_count == 0
    assert report.patterns == ()
    assert report.as_dict()["epistemic_policy"].startswith("Patterns are review candidates")


def test_loads_real_ark_research_library():
    catalog_path = Path(__file__).parents[1] / "data" / "research_library.json"
    analyzer = ResearchPatternAnalyzer.from_catalog_file(catalog_path)
    assert analyzer._source_ids
    assert "concrete-problems-ai-safety" in analyzer._source_ids


def test_catalog_rejects_duplicate_source_ids():
    with pytest.raises(PatternAnalysisError, match="duplicate paper ids"):
        ResearchPatternAnalyzer.from_catalog({
            "papers": [{"id": "same"}, {"id": "same"}]
        })


def test_catalog_rejects_missing_source_ids():
    with pytest.raises(PatternAnalysisError, match="needs a non-empty id"):
        ResearchPatternAnalyzer.from_catalog({"papers": [{"title": "No ID"}]})


def test_rejects_invalid_claim_status_and_duplicate_sources(analyzer):
    invalid_status = claim("a", "alignment", status="guess")
    with pytest.raises(PatternAnalysisError, match="invalid evidence status"):
        analyzer.analyze([invalid_status])

    duplicated = ResearchClaim(
        claim_id="b",
        statement="A sourced claim",
        concept="oversight",
        domain="alignment",
        source_ids=("paper-a", "paper-a"),
        evidence_kind="research_summary",
    )
    with pytest.raises(PatternAnalysisError, match="repeats a source id"):
        analyzer.analyze([duplicated])


def test_rejects_unknown_relation_types(analyzer):
    with pytest.raises(PatternAnalysisError, match="unsupported relation type"):
        invalid = ResearchRelation(
            "a", "b", "guesses", "Unreviewed relation."
        )  # type: ignore[arg-type]
        analyzer.analyze(
            [claim("a", "alignment"), claim("b", "security", source="paper-b")],
            [invalid],
        )



def test_load_claim_graph_and_analyze_against_catalog(tmp_path):
    import json

    catalog = {"papers": [{"id": "paper-a"}, {"id": "paper-b"}]}
    graph = {
        "claims": [
            {
                "claim_id": "a",
                "statement": "Bounded claim A",
                "concept": "oversight",
                "domain": "interpretability",
                "source_ids": ["paper-a"],
                "evidence_kind": "research_summary",
                "status": "interpretation",
            },
            {
                "claim_id": "b",
                "statement": "Bounded claim B",
                "concept": "oversight",
                "domain": "security",
                "source_ids": ["paper-b"],
                "evidence_kind": "research_summary",
                "status": "open_question",
            },
        ],
        "relations": [
            {
                "source_claim": "a",
                "target_claim": "b",
                "relation": "depends_on",
                "rationale": "The second claim depends on the first threat-model boundary.",
            }
        ],
    }
    catalog_path, graph_path = tmp_path / "catalog.json", tmp_path / "graph.json"
    catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
    graph_path.write_text(json.dumps(graph), encoding="utf-8")

    from ark.research.patterns import analyze_files

    report = analyze_files(catalog_path, graph_path)
    assert report.claim_count == 2
    assert report.unresolved_questions == ("b",)
    assert {pattern.pattern_type for pattern in report.patterns} == {
        "cross_domain_convergence", "hidden_dependency_candidate"
    }


def test_load_claim_graph_rejects_missing_fields(tmp_path):
    import json

    from ark.research.patterns import PatternAnalysisError, load_claim_graph

    graph_path = tmp_path / "bad.json"
    graph_path.write_text(json.dumps({"claims": [{"claim_id": "incomplete"}]}), encoding="utf-8")
    with pytest.raises(PatternAnalysisError, match="missing required field"):
        load_claim_graph(graph_path)



def test_rejects_malformed_claim_fields_and_relation_endpoints(analyzer):
    malformed = ResearchClaim(
        claim_id="bad",
        statement=17,  # type: ignore[arg-type]
        concept="oversight",
        domain="alignment",
        source_ids=("paper-a",),
        evidence_kind="research_summary",
    )
    with pytest.raises(PatternAnalysisError, match="statement must be a non-empty string"):
        analyzer.analyze([malformed])

    with pytest.raises(PatternAnalysisError, match="unknown claim"):
        malformed_relation = ResearchRelation(
            ["a"], "a", "supports", "Malformed endpoint"
        )  # type: ignore[arg-type]
        analyzer.analyze([claim("a", "alignment")], [malformed_relation])

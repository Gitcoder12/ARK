from ark.research.xrf.schema import validate_record
from ark.research.xrf.translation import assess_ark_relevance, classify_field
from scripts.update_xrf_feed import make_record, merge_record, render_markdown


def test_classify_field_uses_title_and_abstract():
    assert (
        classify_field("Runtime assurance for autonomous control", "")
        == "control_theory"
    )
    assert (
        classify_field("Immune memory in biological systems", "")
        == "biology_immunology"
    )


def test_relevance_is_explicitly_a_hypothesis():
    result = assess_ark_relevance(
        "control_theory", "Safety controller", "A control barrier function."
    )
    assert result["target_stage"] == "ARK-07"
    assert "unproven" in result["transfer_hypothesis"]
    assert result["implementation_status"] == "research_candidate"


def test_make_record_has_required_provenance_and_translation_fields():
    record = make_record(
        title="Fault isolation in distributed systems",
        authors=["A. Author"],
        abstract="A study of fault isolation.",
        published="2026-12-01",
        url="https://doi.org/10.1234/example",
        source="Crossref",
        doi="10.1234/example",
        field="distributed_systems",
    )
    assert validate_record(record) == []
    assert record["target_stage"] == "ARK-07"
    assert record["evidence_level"] == "discovery_record_unreviewed"


def test_merge_record_deduplicates_by_doi_and_tracks_providers():
    records = {}
    base = make_record(
        title="Fault isolation",
        authors=[],
        abstract="",
        published="2026-12-01",
        url="https://doi.org/10.1234/example",
        source="OpenAlex",
        doi="10.1234/example",
        field="distributed_systems",
    )
    other = {**base, "source": "Crossref", "abstract": "Fault isolation mechanism."}
    merge_record(records, base)
    merge_record(records, other)
    assert len(records) == 1
    merged = next(iter(records.values()))
    assert merged["sources"] == ["OpenAlex", "Crossref"]
    assert merged["abstract"] == "Fault isolation mechanism."


def test_render_markdown_discloses_discovery_limitations():
    rendered = render_markdown(
        {
            "generated_at": "2026-12-31T00:00:00+00:00",
            "sources": ["OpenAlex"],
            "papers": [],
        }
    )
    assert "# XRF" in rendered
    assert "Discovery is not validation" in rendered
    assert "not merged with AIF" in rendered

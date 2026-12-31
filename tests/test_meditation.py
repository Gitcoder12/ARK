import pytest
from ark.research.enlightenment import get_section, validate_catalog
from ark.research.meditation import get_technique, list_techniques

def test_catalog_covers_distinct_practice_families():
    keys={x.key for x in list_techniques()}
    assert {"focused_attention","open_monitoring","body_scan","loving_kindness","compassion","mantra","visualization","jhana_absorption","nondual_awareness"} <= keys

def test_attention_loop_has_measurable_outputs():
    item=get_technique("focused_attention")
    assert "detect distraction" in item.core_operation
    assert "return latency" in item.candidate_measures

def test_jhana_limit_is_explicit():
    assert "one highly experienced practitioner" in get_technique("jhana_absorption").evidence_note

def test_enlightenment_catalog_includes_meditation_and_sources_resolve():
    assert get_section("MEDITATION_TECHNIQUES").key == "MEDITATION_TECHNIQUES"
    assert validate_catalog() == ()

def test_unknown_practice_raises():
    with pytest.raises(KeyError):
        get_technique("not-a-technique")

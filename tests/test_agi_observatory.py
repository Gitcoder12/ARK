from __future__ import annotations

import pytest

from ark.agi_observatory import first_validated, list_milestones, record_milestone, register_model


def _model(db):
    return register_model(db, name="Example Model", developer="Example Lab", version="1.0")


def _record(db, model, **overrides):
    values = {
        "model_id": model["model_id"],
        "category": "AGI",
        "claim": "Broad task performance under a preregistered protocol",
        "status": "independently_verified",
        "criteria_version": "ARK-AGI-0.1",
        "methodology": "Held-out tasks across distinct capability domains",
        "evaluator": "Independent Research Group",
        "evidence_urls": [
            "https://research.example.org/report",
            "https://lab.example.net/evaluation",
        ],
        "evaluation_date": "2026-11-30",
        "limitations": "Synthetic evaluation only",
    }
    values.update(overrides)
    return record_milestone(db, **values)


def test_register_model_is_idempotent(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    first = _model(db)
    second = _model(db)
    assert first["model_id"] == second["model_id"]
    assert list_milestones(db) == []


def test_records_milestone_without_promoting_it_to_validated(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    item = _record(db, model)
    assert item["status"] == "independently_verified"
    assert item["evidence_urls"][0].startswith("https://")
    assert first_validated(db)["AGI"] is None


def test_validated_requires_two_distinct_domains(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    with pytest.raises(ValueError, match="two distinct domains"):
        _record(db, model, status="validated",
                evidence_urls=["https://same.example/a", "https://www.same.example/b"])


def test_validated_requires_independent_human_reviewer(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    with pytest.raises(ValueError, match="independent human reviewer"):
        _record(db, model, status="validated", evaluator="self-reported")


def test_first_validated_is_earliest_per_category(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    _record(db, model, status="validated", evaluation_date="2026-10-01")
    later = register_model(db, name="Second Model", developer="Second Lab", version="2")
    _record(db, later, status="validated", evaluation_date="2026-11-01",
            claim="Second independently reviewed claim")
    winner = first_validated(db)["AGI"]
    assert winner is not None
    assert winner["model_name"] == "Example Model"
    assert winner["evaluation_date"] == "2026-10-01"


def test_rejects_invalid_category_and_non_https_evidence(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    with pytest.raises(ValueError, match="category"):
        _record(db, model, category="Artificial General Intelligence")
    with pytest.raises(ValueError, match="HTTPS"):
        _record(db, model, evidence_urls=["http://example.org/report"])


def test_category_filter(tmp_path):
    db = tmp_path / "observatory.sqlite3"
    model = _model(db)
    _record(db, model, category="RSI")
    assert len(list_milestones(db, category="RSI")) == 1
    assert list_milestones(db, category="ASI") == []

from __future__ import annotations

import json

import pytest

from ark.model_discovery import (
    load_catalog,
    merge_catalog,
    parse_huggingface_catalog,
    parse_openrouter_catalog,
    save_catalog,
)


def test_openrouter_parser_deduplicates_and_marks_candidates_inactive():
    rows = parse_openrouter_catalog(
        {
            "data": [
                {
                    "id": "vendor/model-x",
                    "name": "Model X",
                    "context_length": 128000,
                    "architecture": {"input_modalities": ["text", "image"]},
                },
                {"id": "vendor/model-x", "name": "Model X"},
                {"id": "bad model id"},
                None,
            ]
        },
        discovered_at="2026-12-07T00:00:00+00:00",
    )
    assert len(rows) == 1
    assert rows[0]["provider"] == "openrouter"
    assert rows[0]["enabled"] is False
    assert rows[0]["catalog_only"] is False
    assert rows[0]["context_length"] == 128000


def test_huggingface_parser_only_keeps_text_generation_and_is_catalog_only():
    rows = parse_huggingface_catalog(
        [
            {
                "modelId": "org/text-model",
                "pipeline_tag": "text-generation",
                "downloads": 42,
                "createdAt": "2026-12-06T00:00:00Z",
            },
            {"modelId": "org/image-model", "pipeline_tag": "text-to-image"},
            {"modelId": "org/other", "pipeline_tag": None},
        ],
        discovered_at="2026-12-07T00:00:00+00:00",
    )
    assert [row["model_id"] for row in rows] == ["org/text-model"]
    assert rows[0]["catalog_only"] is True
    assert rows[0]["enabled"] is False


def test_parser_rejects_invalid_catalog_shapes():
    with pytest.raises(ValueError):
        parse_openrouter_catalog([], discovered_at="now")
    with pytest.raises(ValueError):
        parse_huggingface_catalog({}, discovered_at="now")


def test_merge_is_idempotent_and_preserves_operator_decisions():
    existing = [
        {
            "provider": "openrouter",
            "model_id": "vendor/model",
            "status": "blocked",
            "enabled": False,
            "operator_note": "reviewed",
        }
    ]
    incoming = [
        {
            "provider": "openrouter",
            "model_id": "vendor/model",
            "status": "discovered",
            "enabled": False,
            "name": "Updated",
        },
        {
            "provider": "openrouter",
            "model_id": "vendor/new",
            "status": "discovered",
            "enabled": False,
        },
    ]
    merged = merge_catalog(existing, incoming)
    assert len(merged) == 2
    old = next(row for row in merged if row["model_id"] == "vendor/model")
    assert old["status"] == "blocked"
    assert old["enabled"] is False
    assert old["operator_note"] == "reviewed"
    assert old["name"] == "Updated"
    assert merge_catalog(merged, incoming) == merged


def test_catalog_persistence_is_versioned_and_atomic(tmp_path):
    path = tmp_path / "models.json"
    rows = [{"provider": "openrouter", "model_id": "x"}]
    save_catalog(path, rows)
    assert load_catalog(path) == rows
    assert json.loads(path.read_text())["schema_version"] == 1
    assert not path.with_name(path.name + ".tmp").exists()


def test_existing_invalid_schema_fails_closed(tmp_path):
    path = tmp_path / "models.json"
    path.write_text('{"schema_version": 99, "models": []}')
    with pytest.raises(ValueError, match="unsupported"):
        load_catalog(path)


def test_catalog_numeric_metadata_rejects_bool_zero_negative_and_float_values():
    payload = {"data": [
        {"id": "vendor/bool", "context_length": True},
        {"id": "vendor/zero", "context_length": 0},
        {"id": "vendor/negative", "context_length": -1},
        {"id": "vendor/float", "context_length": 128.0},
        {"id": "vendor/valid", "context_length": 4096},
    ]}
    rows = parse_openrouter_catalog(payload, discovered_at="2026-12-31T00:00:00+00:00")
    by_id = {row["model_id"]: row for row in rows}
    assert by_id["vendor/valid"]["context_length"] == 4096
    assert all(
        by_id[key].get("context_length") is None
        for key in ("vendor/bool", "vendor/zero", "vendor/negative", "vendor/float")
    )


def test_huggingface_download_count_rejects_boolean_and_negative_values():
    rows = parse_huggingface_catalog([
        {"modelId": "org/bool", "pipeline_tag": "text-generation", "downloads": True},
        {"modelId": "org/negative", "pipeline_tag": "text-generation", "downloads": -5},
        {"modelId": "org/valid", "pipeline_tag": "text-generation", "downloads": 12},
    ], discovered_at="2026-12-31T00:00:00+00:00")
    by_id = {row["model_id"]: row for row in rows}
    assert by_id["org/valid"]["downloads"] == 12
    assert by_id["org/bool"]["downloads"] is None
    assert by_id["org/negative"]["downloads"] is None


def test_huggingface_zero_download_count_is_preserved():
    rows = parse_huggingface_catalog(
        [
            {
                "modelId": "org/zero",
                "pipeline_tag": "text-generation",
                "downloads": 0,
            }
        ],
        discovered_at="2026-12-31T00:00:00+00:00",
    )
    assert rows[0]["downloads"] == 0

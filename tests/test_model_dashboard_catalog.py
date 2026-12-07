from __future__ import annotations

from ark.model_dashboard import filter_discovered_models


def test_frontier_catalog_search_filters_provider_and_model_id():
    records = [
        {
            "provider": "openrouter",
            "model_id": "zeta/model",
            "name": "Zeta",
            "enabled": False,
        },
        {
            "provider": "huggingface",
            "model_id": "org/qwen-coder",
            "name": "Qwen Coder",
            "enabled": False,
        },
        {
            "provider": "openrouter",
            "model_id": "alpha/model",
            "name": "Alpha",
            "enabled": False,
        },
    ]

    results = filter_discovered_models(records, query="QWEN", provider="HUGGINGFACE")

    assert len(results) == 1
    assert results[0]["model_id"] == "org/qwen-coder"
    assert results[0]["enabled"] is False


def test_frontier_catalog_search_sorts_and_does_not_mutate_source_records():
    records = [
        {"provider": "z-provider", "model_id": "z-model", "enabled": False},
        {"provider": "a-provider", "model_id": "a-model", "enabled": False},
        None,
    ]

    results = filter_discovered_models(records)

    assert [row["provider"] for row in results] == ["a-provider", "z-provider"]
    assert all(row["enabled"] is False for row in records[:2])
    assert len(records) == 3


def test_frontier_catalog_empty_query_returns_all_valid_records():
    records = [
        {"provider": "openrouter", "model_id": "model-a"},
        {"provider": "huggingface", "model_id": "model-b"},
    ]

    assert len(filter_discovered_models(records)) == 2
    assert filter_discovered_models(records, query="missing") == []

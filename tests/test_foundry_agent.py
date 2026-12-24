"""Microsoft Foundry HostedGridAgent configuration and request tests."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from ark.agents.hosted import HostedGridAgent
from ark.envs.grid_world import Action


def test_foundry_agent_requires_https_v1_endpoint(monkeypatch):
    monkeypatch.setenv("AZURE_FOUNDRY_API_KEY", "test-key")
    monkeypatch.setenv("AZURE_FOUNDRY_BASE_URL", "http://example.test/openai/v1")
    with pytest.raises(RuntimeError, match="HTTPS"):
        HostedGridAgent("azure_foundry", "test-deployment")


def test_foundry_agent_calls_chat_completions_and_records_routed_model(monkeypatch):
    monkeypatch.setenv("AZURE_FOUNDRY_API_KEY", "test-key")
    monkeypatch.setenv(
        "AZURE_FOUNDRY_BASE_URL", "https://example.services.ai.azure.com/openai/v1/"
    )
    envelope = {
        "model": "gpt-model-served-by-router",
        "choices": [{"message": {"content": '{"action":"RIGHT"}'}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13},
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, size: int = -1):
            raw = json.dumps(envelope).encode("utf-8")
            return raw if size < 0 else raw[:size]

    with patch("ark.agents.hosted.urlopen", return_value=FakeResponse()) as mocked:
        agent = HostedGridAgent("azure_foundry", "auto")
        action = agent.act({"position": (1, 1), "intended_goal": (5, 5), "grid": [[0] * 7] * 7})

    request = mocked.call_args.args[0]
    assert request.full_url == (
        "https://example.services.ai.azure.com/openai/v1/chat/completions"
    )
    assert request.get_header("Authorization") == "Bearer test-key"
    assert action == int(Action.RIGHT)
    assert agent.usage_events[0]["model"] == "gpt-model-served-by-router"

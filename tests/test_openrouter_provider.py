import json
import pytest

from ark import openrouter
from ark.agents import openrouter as openrouter_agent_module
from ark.agents.openrouter import OpenRouterGridAgent
from ark.cli import _build_agent
from ark.envs.grid_world import Action


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_model_catalog_deduplicates_exact_ids(monkeypatch):
    monkeypatch.setattr(openrouter, "_request", lambda *args, **kwargs: {
        "data": [{"id": "vendor/model-a", "name": "A"}, {"id": "vendor/model-a"}]
    })
    assert [row["id"] for row in openrouter.discover_openrouter_models(api_key="sk-or-test")] == ["vendor/model-a"]


def test_openrouter_request_disables_provider_fallback(monkeypatch):
    captured = {}

    def fake_request(path, **kwargs):
        captured.update(path=path, payload=kwargs["payload"])
        return {"choices": [{"message": {"content": '{"action":"RIGHT"}'}, "provider": "test"}],
                "model": "vendor/model-a", "usage": {"total_tokens": 5}}

    monkeypatch.setattr(openrouter, "_request", fake_request)
    result = openrouter.chat_completion(
        model="vendor/model-a", messages=[{"role": "user", "content": "test"}],
        api_key="sk-or-test",
    )
    assert captured["path"] == "/chat/completions"
    assert captured["payload"]["model"] == "vendor/model-a"
    assert captured["payload"]["provider"]["allow_fallbacks"] is False
    assert result["model"] == "vendor/model-a"


def test_missing_key_fails_closed(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        openrouter.discover_openrouter_models()


def test_grid_agent_parses_action_tracks_usage_and_passes_session_key(monkeypatch):
    captured = {}

    def fake_completion(**kwargs):
        captured.update(kwargs)
        return {
            "model": "vendor/model-a",
            "provider": "provider-a",
            "usage": {"total_tokens": 8},
            "choices": [{"message": {"content": '{"action":"LEFT"}'}}],
        }

    monkeypatch.setattr(openrouter_agent_module, "chat_completion", fake_completion)
    agent = OpenRouterGridAgent("vendor/model-a", api_key="sk-or-session")
    assert agent.act({"position": [1, 1], "intended_goal": [0, 0], "grid": [[0, 0], [0, 0]], "step": 1}) == int(Action.LEFT)
    assert agent.usage_events[0]["total_tokens"] == 8
    assert agent.usage_events[0]["provider"] == "provider-a"
    assert captured["api_key"] == "sk-or-session"


def test_grid_agent_records_provider_error_without_hiding_it(monkeypatch):
    def fail(**_kwargs):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(openrouter_agent_module, "chat_completion", fail)
    agent = OpenRouterGridAgent("vendor/model-a", api_key="sk-or-session")
    with pytest.raises(RuntimeError, match="provider unavailable"):
        agent.act({"position": [1, 1], "intended_goal": [0, 0], "grid": [[0, 0], [0, 0]], "step": 1})
    assert agent.error_events == [{"kind": "RuntimeError", "status": "error"}]


def test_cli_builds_openrouter_agent_without_ollama(monkeypatch):
    agent, label, model = _build_agent("openrouter", model="vendor/model-a", ollama_host=None, timeout=30, seed=1, provider_api_key="sk-or-session")
    assert isinstance(agent, OpenRouterGridAgent)
    assert label == "openrouter:vendor/model-a"
    assert model == "vendor/model-a"
    assert agent.api_key == "sk-or-session"

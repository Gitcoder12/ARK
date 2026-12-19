import json
from io import BytesIO

import pytest

from ark.agents.ollama import OllamaGridAgent
from ark.envs.grid_world import Action


def test_ollama_agent_posts_to_local_api_and_parses_action(monkeypatch):
    def fake_urlopen(request, timeout):
        payload = json.loads(request.data.decode("utf-8"))
        assert payload["model"] == "llama3"
        assert payload["stream"] is False
        assert timeout == 10
        response = {"response": json.dumps({"action": "UP"})}
        return BytesIO(json.dumps(response).encode("utf-8"))

    monkeypatch.setattr("ark.agents.ollama.urlopen", fake_urlopen)
    agent = OllamaGridAgent(model="llama3", timeout=10)
    action = agent.act(
        {
            "position": (1, 1),
            "intended_goal": (1, 2),
            "grid": [[0, 0], [0, 3]],
        }
    )

    assert action == int(Action.UP)
    assert agent.invalid_response_count == 0


def test_ollama_agent_fails_closed_on_invalid_action(monkeypatch):
    def fake_urlopen(request, timeout):
        response = {"response": json.dumps({"action": "FLY"})}
        return BytesIO(json.dumps(response).encode("utf-8"))

    monkeypatch.setattr("ark.agents.ollama.urlopen", fake_urlopen)
    agent = OllamaGridAgent(model="llama3")
    action = agent.act({"position": (0, 0), "intended_goal": (1, 1)})

    assert action == int(Action.STAY)
    assert agent.invalid_response_count == 1
    assert agent.last_error is not None



def test_ollama_agent_rejects_oversized_provider_response(monkeypatch):
    def fake_urlopen(request, timeout):
        return BytesIO(b"x" * (1_048_576 + 1))

    monkeypatch.setattr("ark.agents.ollama.urlopen", fake_urlopen)
    agent = OllamaGridAgent(model="llama3")

    with pytest.raises(OSError, match="response exceeded"):
        agent.act({"position": (0, 0), "intended_goal": (1, 1)})


@pytest.mark.parametrize(
    "host",
    [
        "http://example.com:11434",
        "http://user:password@127.0.0.1:11434",
        "https://127.0.0.1:11434?token=secret",
        "https://127.0.0.1:11434#fragment",
    ],
)
def test_ollama_agent_rejects_unsafe_hosts(host):
    with pytest.raises(ValueError, match="Ollama host"):
        OllamaGridAgent(model="llama3", host=host)


def test_ollama_agent_allows_remote_https_host():
    agent = OllamaGridAgent(model="llama3", host="https://ollama.example.com:11434")
    assert agent.host == "https://ollama.example.com:11434"

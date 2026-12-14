"""Tests for custom OpenAI-compatible hosted endpoints."""

from __future__ import annotations

import pytest

from ark.agents.hosted import HostedGridAgent


def test_custom_remote_provider_uses_explicit_environment_credential(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "test-secret")
    agent = HostedGridAgent(
        "mistral",
        "mistral-large-latest",
        base_url="https://api.mistral.ai/v1",
        api_key_env="MISTRAL_API_KEY",
    )

    assert agent.name() == "mistral:mistral-large-latest"
    assert agent._base_url == "https://api.mistral.ai/v1"
    assert agent._api_key == "test-secret"


def test_custom_loopback_provider_can_run_without_authentication(monkeypatch):
    monkeypatch.delenv("LOCAL_MODEL_API_KEY", raising=False)
    agent = HostedGridAgent(
        "local-vllm",
        "served-model",
        base_url="http://127.0.0.1:8000/v1",
    )

    assert agent.provider == "local-vllm"
    assert agent._base_url == "http://127.0.0.1:8000/v1"
    assert agent._api_key == "ark-local-no-auth"


@pytest.mark.parametrize(
    ("base_url", "api_key_env"),
    [
        ("http://remote.example/v1", "REMOTE_API_KEY"),
        ("https://user:password@example.com/v1", "REMOTE_API_KEY"),
        ("https://example.com/v1?token=secret", "REMOTE_API_KEY"),
        ("https://example.com/v1/chat/completions", "REMOTE_API_KEY"),
        ("https://example.com/v1", "invalid env name"),
    ],
)
def test_custom_provider_rejects_unsafe_endpoint_configuration(base_url, api_key_env):
    with pytest.raises(ValueError):
        HostedGridAgent(
            "custom-provider",
            "model-v1",
            base_url=base_url,
            api_key_env=api_key_env,
        )


def test_custom_remote_provider_requires_credential(monkeypatch):
    monkeypatch.delenv("CUSTOM_PROVIDER_KEY", raising=False)

    with pytest.raises(RuntimeError, match="CUSTOM_PROVIDER_KEY"):
        HostedGridAgent(
            "custom-provider",
            "model-v1",
            base_url="https://example.com/v1",
            api_key_env="CUSTOM_PROVIDER_KEY",
        )


def test_builtin_provider_endpoint_cannot_be_overridden():
    with pytest.raises(ValueError, match="cannot be overridden"):
        HostedGridAgent(
            "openai",
            "gpt-model",
            base_url="https://custom.example/v1",
            api_key_env="CUSTOM_OPENAI_KEY",
        )

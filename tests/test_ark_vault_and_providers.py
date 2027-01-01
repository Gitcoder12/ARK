"""Unit tests for ARK V-03 credential vault boundary and pinned provider adapters."""

from __future__ import annotations

import pytest

from ark.credentials import (
    ArkCredentialError,
    ArkCredentialStore,
    redact_secrets,
    resolve_provider_credential,
)
from ark.providers import (
    LocalLoopbackAdapter,
    ProviderConfigError,
    create_provider_adapter,
    list_configured_providers,
)


class _SecureBackend:
    __module__ = "keyring.backends.SecretService"
    priority = 5


class _PlaintextBackend:
    __module__ = "keyrings.alt.file"
    priority = 5


class _ZeroPriorityBackend:
    __module__ = "keyring.backends.SecretService"
    priority = 0


class _FakeKeyring:
    def __init__(self, backend):
        self._backend = backend
        self._data: dict[tuple[str, str], str] = {}

    def get_keyring(self):
        return self._backend

    def set_password(self, service: str, key: str, value: str) -> None:
        self._data[(service, key)] = value

    def get_password(self, service: str, key: str) -> str | None:
        return self._data.get((service, key))

    def delete_password(self, service: str, key: str) -> None:
        self._data.pop((service, key), None)


def test_ark_credential_store_namespace_and_roundtrip():
    kr = _FakeKeyring(_SecureBackend())
    store = ArkCredentialStore(keyring_module=kr)
    assert store.service_name == "ark"

    store.set("deepseek", "  tok-value-123  ")
    assert store.get("deepseek") == "tok-value-123"
    assert ("ark", "deepseek") in kr._data
    assert ("repoforge", "deepseek") not in kr._data
    assert store.delete("deepseek") is True
    assert store.delete("deepseek") is False


def test_rejects_plaintext_and_zero_priority_backends():
    with pytest.raises(ArkCredentialError, match="untrusted keyring backend"):
        ArkCredentialStore(keyring_module=_FakeKeyring(_PlaintextBackend()))

    with pytest.raises(ArkCredentialError, match="non-positive priority"):
        ArkCredentialStore(keyring_module=_FakeKeyring(_ZeroPriorityBackend()))


def test_env_precedence_over_keyring_and_secret_redaction(monkeypatch):
    kr = _FakeKeyring(_SecureBackend())
    store = ArkCredentialStore(keyring_module=kr)
    store.set("deepseek", "from-keyring-secret")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    tok, src = resolve_provider_credential("deepseek", "DEEPSEEK_API_KEY", store=store)
    assert tok == "from-keyring-secret"
    assert src == "keyring:ark"

    monkeypatch.setenv("DEEPSEEK_API_KEY", "from-env-secret")
    tok2, src2 = resolve_provider_credential("deepseek", "DEEPSEEK_API_KEY", store=store)
    assert tok2 == "from-env-secret"
    assert src2 == "env:DEEPSEEK_API_KEY"

    cleaned = redact_secrets("Authorization: Bearer sk-1234567890abcdef123456 failed")
    assert "sk-1234567890abcdef123456" not in cleaned
    assert "[REDACTED]" in cleaned


def test_provider_factory_rejects_override_and_remote_local_endpoints(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    adapter = create_provider_adapter("deepseek:deepseek-chat")
    assert adapter.label == "deepseek:deepseek-chat"

    with pytest.raises(ProviderConfigError, match="cannot override pinned endpoint"):
        create_provider_adapter(
            "deepseek:deepseek-chat", endpoint_url="https://evil.example.com/v1"
        )

    with pytest.raises(ProviderConfigError, match="loopback"):
        LocalLoopbackAdapter(
            provider="ollama",
            model="llama3",
            endpoint_url="http://10.0.0.5:11434/v1/chat/completions",
        )

    local = create_provider_adapter("ollama:qwen2.5-coder")
    assert local.credential_source == "local:loopback"

    status = list_configured_providers()
    assert "deepseek" in status
    assert "anthropic" not in status

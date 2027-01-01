"""ARK-owned fail-closed credential boundary (V-03, following V-02 assessment).

Wraps OS-backed keyring storage under an isolated `ark` service namespace
(never sharing RepoForge's namespace), rejects plaintext/untrusted backends,
enforces explicit `env > keyring` precedence, and redacts secrets from logs.
"""

from __future__ import annotations

import os
import re
from typing import Any

PROVIDER_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
ALLOWED_KEYRING_MODULES = frozenset(
    {
        "keyring.backends.Windows",
        "keyring.backends.macOS",
        "keyring.backends.SecretService",
    }
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bgsk_[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bsk-or-v1-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"(?i)(authorization:\s*bearer\s+)[^\s\"']+"),
)


class ArkCredentialError(RuntimeError):
    """Raised when a secure credential backend is unavailable or fails."""


def validate_provider_name(provider: str) -> str:
    """Validate and normalize a provider identifier."""
    if not isinstance(provider, str):
        raise ValueError("provider must be a string")
    normalized = provider.strip().lower()
    if not PROVIDER_NAME_RE.fullmatch(normalized):
        raise ValueError(f"invalid provider name: {provider!r}")
    return normalized


def redact_secrets(text: str) -> str:
    """Scrub API keys and bearer tokens from logs, errors, and artifacts."""
    redacted = text
    for pat in _SECRET_PATTERNS:
        if pat.groups:
            redacted = pat.sub(r"\1[REDACTED]", redacted)
        else:
            redacted = pat.sub("[REDACTED]", redacted)
    return redacted


class ArkCredentialStore:
    """Fail-closed OS keyring boundary scoped to the `ark` service namespace."""

    def __init__(
        self,
        *,
        service_name: str = "ark",
        keyring_module: Any | None = None,
    ) -> None:
        if not isinstance(service_name, str) or not PROVIDER_NAME_RE.fullmatch(
            service_name.strip().lower()
        ):
            raise ValueError("service_name must be a valid lowercase identifier")
        self.service_name = service_name.strip().lower()
        resolved_keyring: Any = keyring_module
        if resolved_keyring is None:
            try:
                import keyring as _keyring  # type: ignore[import-not-found]
            except ImportError as exc:
                raise ArkCredentialError(
                    "OS keyring package is not installed; install `keyring>=25.0` or use env vars"
                ) from exc
            resolved_keyring = _keyring
        self._keyring: Any = resolved_keyring
        self._verify_secure_backend()

    def _verify_secure_backend(self) -> None:
        try:
            backend = self._keyring.get_keyring()
        except Exception as exc:
            raise ArkCredentialError("unable to inspect active OS keyring backend") from exc

        backend_mod = getattr(type(backend), "__module__", "")
        priority = getattr(backend, "priority", 0)
        if isinstance(priority, bool) or not isinstance(priority, (int, float)) or priority <= 0:
            raise ArkCredentialError("active keyring backend has non-positive priority")
        if not any(
            backend_mod == allowed or backend_mod.startswith(f"{allowed}.")
            for allowed in ALLOWED_KEYRING_MODULES
        ):
            raise ArkCredentialError(
                f"untrusted keyring backend {backend_mod!r} rejected (no plaintext fallback)"
            )

    def set(self, provider: str, token: str) -> None:
        prov = validate_provider_name(provider)
        if not isinstance(token, str) or not token.strip():
            raise ValueError("credential token must be a non-empty string")
        try:
            self._keyring.set_password(self.service_name, prov, token.strip())
        except Exception as exc:
            raise ArkCredentialError(f"failed storing credential for {prov}") from exc

    def get(self, provider: str) -> str | None:
        prov = validate_provider_name(provider)
        try:
            val = self._keyring.get_password(self.service_name, prov)
        except Exception as exc:
            raise ArkCredentialError(f"failed reading credential for {prov}") from exc
        if val is None:
            return None
        cleaned = str(val).strip()
        return cleaned or None

    def delete(self, provider: str) -> bool:
        prov = validate_provider_name(provider)
        if self.get(prov) is None:
            return False
        try:
            self._keyring.delete_password(self.service_name, prov)
            return True
        except Exception as exc:
            raise ArkCredentialError(f"failed deleting credential for {prov}") from exc


def resolve_provider_credential(
    provider: str,
    env_var: str | None,
    *,
    store: ArkCredentialStore | None = None,
) -> tuple[str, str]:
    """Resolve credential with explicit `env > keyring` precedence; never falls back to plaintext.

    Returns `(token, source)` where `source` is `"env:<VAR>"` or `"keyring:ark"`.
    """
    prov = validate_provider_name(provider)
    if env_var:
        env_val = os.getenv(env_var, "").strip()
        if env_val:
            return env_val, f"env:{env_var}"
    if store is not None:
        val = store.get(prov)
        if val:
            return val, f"keyring:{store.service_name}"
    raise ArkCredentialError(
        f"missing credential for provider {prov!r} "
        f"(set {env_var or 'provider env var'} or store in OS keyring)"
    )

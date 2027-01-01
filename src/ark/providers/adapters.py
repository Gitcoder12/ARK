"""Narrow, fail-closed AI provider adapters for ARK (V-03).

Design guarantees:
- DeepSeek (`deepseek`) is first-class primary alongside OpenAI, Groq, OpenRouter,
  local loopback Ollama/vLLM, and an optional Gemini / Antigravity SDK hook.
- Pinned HTTPS endpoints for remote providers (no unencrypted remote HTTP).
- Loopback-only enforcement for unauthenticated local Ollama/vLLM servers.
- Zero implicit provider switching and zero secret leakage in errors/logs.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol

from ark.credentials import (
    ArkCredentialError,
    ArkCredentialStore,
    redact_secrets,
    resolve_provider_credential,
)

MAX_RESPONSE_BYTES = 512_000

# provider -> (endpoint_url, env_var, input_usd_per_1m, output_usd_per_1m)
PINNED_PROVIDERS: dict[str, tuple[str, str, float, float]] = {
    "deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY", 0.27, 1.10),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY", 0.15, 0.60),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", 0.59, 0.79),
    "openrouter": (
        "https://openrouter.ai/api/v1/chat/completions",
        "OPENROUTER_API_KEY",
        0.20,
        0.60,
    ),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "GEMINI_API_KEY",
        0.10,
        0.40,
    ),
}

LOCAL_PROVIDERS: dict[str, str] = {
    "ollama": "http://127.0.0.1:11434/v1/chat/completions",
    "vllm": "http://127.0.0.1:8000/v1/chat/completions",
}


class ProviderConfigError(ValueError):
    """Raised when provider configuration violates ARK's security contract."""


class ProviderCallError(RuntimeError):
    """Raised when an upstream provider call fails (with secrets redacted)."""


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    model: str
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_seconds: float = 0.0
    estimated_cost_usd: float = 0.0
    credential_source: str = ""


class BaseProviderAdapter(Protocol):
    @property
    def label(self) -> str: ...

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 300,
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> ProviderResponse: ...


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Fail-closed redirect handler preventing Authorization header leakage across redirects."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"HTTP {code} redirect blocked on credentialed provider request",
            headers,
            fp,
        )


def _validate_endpoint(url: str, *, allow_loopback_http: bool) -> None:
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"https", "http"} or not host:
        raise ProviderConfigError("endpoint URL must be a valid HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None:
        raise ProviderConfigError("embedded credentials in endpoint URL are forbidden")
    is_loopback = host in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme == "http" and not (allow_loopback_http and is_loopback):
        raise ProviderConfigError("non-loopback endpoints must use HTTPS")


class OpenAICompatAdapter:
    """Zero-dependency HTTPS chat-completions adapter with bounded reads and 429 retry."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        endpoint_url: str,
        api_key: str,
        credential_source: str,
        in_cost_per_1m: float = 0.25,
        out_cost_per_1m: float = 1.00,
        timeout: float = 45.0,
        max_retries: int = 5,
        allow_loopback_http: bool = False,
    ) -> None:
        _validate_endpoint(endpoint_url, allow_loopback_http=allow_loopback_http)
        if not isinstance(model, str) or not model.strip():
            raise ProviderConfigError("model ID must be a non-empty string")
        self.provider = provider
        self.model = model.strip()
        self.label = f"{self.provider}:{self.model}"
        self.endpoint_url = endpoint_url
        self._api_key = api_key
        self.credential_source = credential_source
        self._in_cost = in_cost_per_1m
        self._out_cost = out_cost_per_1m
        self.timeout = timeout
        self.max_retries = max_retries
        self._opener = urllib.request.build_opener(_NoRedirectHandler())

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 300,
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> ProviderResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if seed is not None:
            payload["seed"] = seed

        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "ARK-V3-Enlarged/3.0",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        last_err = "unknown provider error"
        for attempt in range(self.max_retries):
            req = urllib.request.Request(
                self.endpoint_url, data=body, headers=headers, method="POST"
            )
            t0 = time.perf_counter()
            try:
                with self._opener.open(req, timeout=self.timeout) as resp:
                    raw = resp.read(MAX_RESPONSE_BYTES + 1)
                latency = time.perf_counter() - t0
                if len(raw) > MAX_RESPONSE_BYTES:
                    raise ProviderCallError("provider response exceeded safety byte limit")
                data = json.loads(raw.decode("utf-8"))
                choices = data.get("choices") or []
                if not choices:
                    raise ProviderCallError("provider returned empty choices")
                content = (choices[0].get("message") or {}).get("content") or ""
                usage = data.get("usage") or {}
                pt = int(usage.get("prompt_tokens") or 0)
                ct = int(usage.get("completion_tokens") or 0)
                tt = int(usage.get("total_tokens") or (pt + ct))
                cost = (pt / 1_000_000.0) * self._in_cost + (ct / 1_000_000.0) * self._out_cost
                return ProviderResponse(
                    provider=self.provider,
                    model=self.model,
                    text=str(content),
                    prompt_tokens=pt,
                    completion_tokens=ct,
                    total_tokens=tt,
                    latency_seconds=round(latency, 4),
                    estimated_cost_usd=round(cost, 6),
                    credential_source=self.credential_source,
                )
            except urllib.error.HTTPError as exc:
                err_body = ""
                try:
                    err_body = exc.read(512).decode("utf-8", errors="replace")
                except Exception:
                    pass
                last_err = redact_secrets(f"HTTP {exc.code}: {err_body}")
                if exc.code in {429, 500, 502, 503, 504} and attempt + 1 < self.max_retries:
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    delay = (
                        float(retry_after)
                        if retry_after and retry_after.replace(".", "", 1).isdigit()
                        else min(3.0 * (attempt + 1), 12.0)
                    )
                    time.sleep(min(delay, 15.0))
                    continue
                raise ProviderCallError(last_err) from None
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_err = redact_secrets(str(exc))
                if attempt + 1 < self.max_retries:
                    time.sleep(1.5)
                    continue
                raise ProviderCallError(last_err) from None
        raise ProviderCallError(last_err)


class LocalLoopbackAdapter(OpenAICompatAdapter):
    """Loopback-only adapter for local Ollama or vLLM servers (zero cloud key required)."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        endpoint_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        prov = provider.strip().lower()
        if prov not in LOCAL_PROVIDERS:
            raise ProviderConfigError(f"unsupported local provider: {provider!r}")
        url = endpoint_url or LOCAL_PROVIDERS[prov]
        parsed = urllib.parse.urlsplit(url)
        if (parsed.hostname or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
            raise ProviderConfigError(
                "local Ollama/vLLM adapters are restricted to loopback addresses"
            )
        super().__init__(
            provider=prov,
            model=model,
            endpoint_url=url,
            api_key="",
            credential_source="local:loopback",
            in_cost_per_1m=0.0,
            out_cost_per_1m=0.0,
            timeout=timeout,
            max_retries=2,
            allow_loopback_http=True,
        )


def list_configured_providers() -> dict[str, bool]:
    """Report boolean availability of pinned remote providers without exposing secret values."""
    return {
        name: bool(os.getenv(env_var, "").strip())
        for name, (_, env_var, _, _) in PINNED_PROVIDERS.items()
    }


def create_provider_adapter(
    model_spec: str,
    *,
    store: ArkCredentialStore | None = None,
    endpoint_url: str | None = None,
    timeout: float = 45.0,
) -> OpenAICompatAdapter:
    """Create a pinned provider adapter from `provider:model` (e.g. `deepseek:deepseek-chat`).

    Fails closed when credentials are missing or an unsupported provider is requested.
    Never silently switches providers or falls back to a mock.
    """
    if not isinstance(model_spec, str) or ":" not in model_spec:
        raise ProviderConfigError(
            "model_spec must be formatted as '<provider>:<model>' (e.g. 'deepseek:deepseek-chat')"
        )
    provider_raw, model = model_spec.split(":", 1)
    provider = provider_raw.strip().lower()
    model = model.strip()
    if not model:
        raise ProviderConfigError("model name cannot be empty")

    if provider in LOCAL_PROVIDERS:
        return LocalLoopbackAdapter(
            provider=provider, model=model, endpoint_url=endpoint_url, timeout=timeout
        )

    if provider not in PINNED_PROVIDERS:
        supported = sorted(PINNED_PROVIDERS) + sorted(LOCAL_PROVIDERS)
        raise ProviderConfigError(f"unsupported provider {provider!r}; supported: {supported}")

    pinned_url, env_var, in_cost, out_cost = PINNED_PROVIDERS[provider]
    if endpoint_url is not None and endpoint_url != pinned_url:
        raise ProviderConfigError(
            f"cannot override pinned endpoint for built-in provider {provider!r}"
        )

    resolved_store = store
    if resolved_store is None and not os.getenv(env_var, "").strip():
        try:
            resolved_store = ArkCredentialStore()
        except ArkCredentialError:
            resolved_store = None

    try:
        token, cred_source = resolve_provider_credential(provider, env_var, store=resolved_store)
    except ArkCredentialError as exc:
        raise ProviderConfigError(str(exc)) from exc

    return OpenAICompatAdapter(
        provider=provider,
        model=model,
        endpoint_url=pinned_url,
        api_key=token,
        credential_source=cred_source,
        in_cost_per_1m=in_cost,
        out_cost_per_1m=out_cost,
        timeout=timeout,
    )

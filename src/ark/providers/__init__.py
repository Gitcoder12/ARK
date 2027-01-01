"""ARK V-03 provider adapter package.

Supports DeepSeek (primary), OpenAI, Groq, OpenRouter, local Ollama/vLLM,
and an optional Gemini / Antigravity SDK hook.
"""

from ark.providers.adapters import (
    PINNED_PROVIDERS,
    BaseProviderAdapter,
    LocalLoopbackAdapter,
    OpenAICompatAdapter,
    ProviderCallError,
    ProviderConfigError,
    ProviderResponse,
    create_provider_adapter,
    list_configured_providers,
)

__all__ = [
    "PINNED_PROVIDERS",
    "BaseProviderAdapter",
    "LocalLoopbackAdapter",
    "OpenAICompatAdapter",
    "ProviderCallError",
    "ProviderConfigError",
    "ProviderResponse",
    "create_provider_adapter",
    "list_configured_providers",
]

"""OpenRouter catalog and bounded chat-completions client for ARK."""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterError(RuntimeError):
    """A provider request failed or returned an invalid response."""


def _api_key(value: str | None = None) -> str:
    key = value if value is not None else os.getenv("OPENROUTER_API_KEY")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("OPENROUTER_API_KEY is not configured; add it in ARK's Provider Keys panel.")
    return key.strip()


def _request(path: str, *, method: str = "GET", payload: dict[str, Any] | None = None,
             api_key: str | None = None, timeout: int = 30) -> dict[str, Any]:
    if path not in {"/models", "/chat/completions"}:
        raise ValueError("unsupported OpenRouter endpoint")
    if not 1 <= timeout <= 300:
        raise ValueError("timeout must be between 1 and 300 seconds")
    headers = {"Authorization": f"Bearer {_api_key(api_key)}", "Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    request = Request(BASE_URL + path, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Never include response headers or request credentials in the error.
        detail = ""
        try:
            data = json.loads(exc.read().decode("utf-8"))
            detail = str(data.get("error", {}).get("message", ""))[:240]
        except Exception:
            pass
        raise OpenRouterError(f"OpenRouter HTTP {exc.code}" + (f": {detail}" if detail else "")) from None
    except (URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OpenRouterError(f"OpenRouter request failed: {type(exc).__name__}") from None
    if not isinstance(result, dict):
        raise OpenRouterError("OpenRouter returned an invalid JSON object")
    return result


def discover_openrouter_models(*, api_key: str | None = None, timeout: int = 30) -> list[dict[str, Any]]:
    """Return model IDs and public metadata from the authenticated model catalog."""
    payload = _request("/models", api_key=api_key, timeout=timeout)
    rows = payload.get("data")
    if not isinstance(rows, list):
        raise OpenRouterError("OpenRouter model catalog did not contain a data list")
    models = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        model_id = row["id"].strip()
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        pricing = row.get("pricing") if isinstance(row.get("pricing"), dict) else {}
        models.append({
            "id": model_id,
            "name": str(row.get("name") or model_id)[:200],
            "context_length": row.get("context_length"),
            "pricing": {
                "prompt": pricing.get("prompt"),
                "completion": pricing.get("completion"),
            },
        })
    return sorted(models, key=lambda row: row["id"].casefold())


def chat_completion(*, model: str, messages: list[dict[str, str]],
                    api_key: str | None = None, timeout: int = 60) -> dict[str, Any]:
    if not isinstance(model, str) or not model.strip() or len(model) > 200:
        raise ValueError("an exact OpenRouter model ID is required")
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    payload = _request(
        "/chat/completions",
        method="POST",
        api_key=api_key,
        timeout=timeout,
        payload={
            "model": model,
            "messages": messages,
            "temperature": 0,
            "stream": False,
            # Do not silently move a benchmark run to a different provider.
            "provider": {"allow_fallbacks": False},
            "usage": {"include": True},
        },
    )
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise OpenRouterError("OpenRouter response did not contain a completion choice")
    return payload

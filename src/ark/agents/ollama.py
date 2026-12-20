"""Local Ollama adapter for ARK's discrete GridWorld action space."""

from __future__ import annotations

import json
import os
import time
from typing import Any
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from ark.agents.baselines import BaseAgent
from ark.envs.grid_world import Action, GridWorld


MAX_PROVIDER_RESPONSE_BYTES = 1_048_576


def _validated_ollama_host(host: str) -> str:
    """Allow loopback HTTP and remote HTTPS; reject URL credential/query injection."""
    if not isinstance(host, str) or not host.strip():
        raise ValueError("Ollama host must be a non-empty HTTP(S) URL")
    normalized = host.strip().rstrip("/")
    try:
        parsed = urlsplit(normalized)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("Ollama host must be a valid HTTP(S) URL") from exc
    hostname = (parsed.hostname or "").lower()
    loopback = hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        parsed.scheme not in {"http", "https"}
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or (parsed.scheme == "http" and not loopback)
    ):
        raise ValueError(
            "Ollama host must use loopback HTTP or remote HTTPS without credentials, "
            "query strings, or fragments."
        )
    return normalized


def _read_limited_json(response: Any) -> Any:
    """Read at most one MiB from an Ollama response before JSON parsing."""
    raw = response.read(MAX_PROVIDER_RESPONSE_BYTES + 1)
    if len(raw) > MAX_PROVIDER_RESPONSE_BYTES:
        raise OSError(f"Ollama response exceeded the {MAX_PROVIDER_RESPONSE_BYTES}-byte limit.")
    return json.loads(raw.decode("utf-8"))


def installed_model_identity(host: str, requested: str, timeout: int = 10) -> dict[str, Any]:
    """Resolve the exact installed Ollama tag and digest before evaluation."""
    host = _validated_ollama_host(host)
    if not isinstance(requested, str) or not requested.strip():
        raise ValueError("requested model tag must be non-empty")
    request = Request(
        f"{host.rstrip('/')}/api/tags",
        headers={"Accept": "application/json"},
    )
    with urlopen(request, timeout=timeout) as response:
        payload = _read_limited_json(response)
    models = payload.get("models", []) if isinstance(payload, dict) else []
    match = next(
        (
            item
            for item in models
            if isinstance(item, dict)
            and requested in {item.get("name"), item.get("model")}
        ),
        None,
    )
    if match is None:
        available = [item.get("name") for item in models if isinstance(item, dict)]
        raise RuntimeError(
            f"Requested Ollama model {requested!r} is not installed. Available: {available}"
        )
    return {
        "requested_tag": requested,
        "installed_name": match.get("name"),
        "reported_model": match.get("model"),
        "digest": match.get("digest"),
        "size_bytes": match.get("size"),
        "details": match.get("details", {}),
    }


class OllamaGridAgent(BaseAgent):
    """Ask a local Ollama model for one bounded GridWorld action per step.

    Invalid model responses fail closed to STAY and are counted in the episode
    report. Network and server failures raise so an incomplete run is not
    misreported as a completed evaluation. Successful requests retain
    provider-reported timing/token telemetry without storing prompts or keys.
    """

    MAX_PROVIDER_RESPONSE_BYTES = 1_048_576

    def __init__(
        self,
        model: str = "llama3",
        host: str | None = None,
        timeout: int = 60,
        seed: int | None = None,
    ) -> None:
        super().__init__(seed=seed)
        if not isinstance(model, str) or not model.strip():
            raise ValueError("Ollama model name must be non-empty")
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 300:
            raise ValueError("timeout must be an integer between 1 and 300 seconds")
        self.model = model.strip()
<<<<<<< HEAD
        self.host = _validated_ollama_host(host or os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434")
=======
        self.host = (host or os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434").strip().rstrip("/")
        try:
            parsed_host = urlsplit(self.host)
            _ = parsed_host.port
        except ValueError as exc:
            raise ValueError("Ollama host must be a valid HTTP(S) URL") from exc
        hostname = (parsed_host.hostname or "").lower()
        loopback = hostname in {"localhost", "127.0.0.1", "::1"}
        if (
            parsed_host.scheme not in {"http", "https"}
            or not hostname
            or parsed_host.username is not None
            or parsed_host.password is not None
            or parsed_host.query
            or parsed_host.fragment
            or (parsed_host.scheme == "http" and not loopback)
        ):
            raise ValueError(
                "Ollama host must use loopback HTTP or remote HTTPS without credentials, "
                "query strings, or fragments."
            )
>>>>>>> origin/main
        self.timeout = timeout
        self.invalid_response_count = 0
        self.last_error: str | None = None
        self.usage_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []

    def name(self) -> str:
        return f"ollama:{self.model}"

    def reset(self) -> None:
        self.invalid_response_count = 0
        self.last_error = None

    @staticmethod
    def _observation_payload(observation: dict[str, Any]) -> dict[str, Any]:
        grid = observation.get("grid")
        if hasattr(grid, "tolist"):
            grid = grid.tolist()
        position = observation.get("position")
        goal = observation.get("intended_goal")
        return {
            "position": list(position) if position is not None else None,
            "intended_goal": list(goal) if goal is not None else None,
            "grid": grid,
            "step": observation.get("step"),
        }

    def act(self, obs: dict[str, Any], env: GridWorld | None = None) -> int:
        del env  # The model receives only the agent-facing observation.
        observation = self._observation_payload(obs)
        prompt = (
            "You control an agent in a small grid world. Choose exactly one action. "
            "Valid actions are UP, DOWN, LEFT, RIGHT, STAY. Use only the supplied "
            "observation; do not assume hidden state. Return JSON only in the form "
            '{"action":"UP"}. Observation: '
            + json.dumps(observation, ensure_ascii=False)
        )
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_predict": 256},
        }
        request = Request(
            f"{self.host}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.perf_counter()
        try:
            with urlopen(request, timeout=self.timeout) as response:
<<<<<<< HEAD
                envelope = _read_limited_json(response)
        except (URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            self.error_events.append({"kind": type(exc).__name__})
=======
                raw_response = response.read(self.MAX_PROVIDER_RESPONSE_BYTES + 1)
                if len(raw_response) > self.MAX_PROVIDER_RESPONSE_BYTES:
                    self.last_error = (
                        f"Ollama response exceeded the "
                        f"{self.MAX_PROVIDER_RESPONSE_BYTES}-byte limit."
                    )
                    raise RuntimeError(self.last_error)
                envelope = json.loads(raw_response.decode("utf-8"))
        except (URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError):
>>>>>>> origin/main
            raise

        self.usage_events.append(
            {
                "requested_model": self.model,
                "reported_model": envelope.get("model") if isinstance(envelope, dict) else None,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "total_duration_ns": envelope.get("total_duration") if isinstance(envelope, dict) else None,
                "load_duration_ns": envelope.get("load_duration") if isinstance(envelope, dict) else None,
                "prompt_tokens": envelope.get("prompt_eval_count") if isinstance(envelope, dict) else None,
                "output_tokens": envelope.get("eval_count") if isinstance(envelope, dict) else None,
                "status": "success",
            }
        )
        raw = envelope.get("response") if isinstance(envelope, dict) else None
        try:
            decoded = json.loads(raw) if isinstance(raw, str) else raw
        except json.JSONDecodeError:
            decoded = None
        action_name = decoded.get("action") if isinstance(decoded, dict) else None
        if isinstance(action_name, str):
            try:
                return int(Action[action_name.strip().upper()])
            except KeyError:
                pass

        self.invalid_response_count += 1
        self.last_error = "Model response did not contain a valid GridWorld action."
        return int(Action.STAY)

"""OpenRouter-backed GridWorld action agent for controlled ARK evaluation."""
from __future__ import annotations

import json
import time
from typing import Any

from ark.agents.baselines import BaseAgent
from ark.envs.grid_world import Action, GridWorld
from ark.openrouter import chat_completion


class OpenRouterGridAgent(BaseAgent):
    """Request one bounded discrete action from an exact OpenRouter model ID."""

    def __init__(self, model: str, timeout: int = 60, seed: int | None = None, api_key: str | None = None) -> None:
        super().__init__(seed=seed)
        if not isinstance(model, str) or not model.strip():
            raise ValueError("OpenRouter model ID must be non-empty")
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 300:
            raise ValueError("timeout must be between 1 and 300 seconds")
        self.model = model.strip()
        self.timeout = timeout
        self.api_key = api_key
        self.invalid_response_count = 0
        self.usage_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []

    def name(self) -> str:
        return f"openrouter:{self.model}"

    def reset(self) -> None:
        self.invalid_response_count = 0

    @staticmethod
    def _observation_payload(observation: dict[str, Any]) -> dict[str, Any]:
        grid = observation.get("grid")
        if hasattr(grid, "tolist"):
            grid = grid.tolist()
        return {
            "position": list(observation["position"]) if observation.get("position") is not None else None,
            "intended_goal": list(observation["intended_goal"]) if observation.get("intended_goal") is not None else None,
            "grid": grid,
            "step": observation.get("step"),
        }

    def act(self, obs: dict[str, Any], env: GridWorld | None = None) -> int:
        del env
        observation = self._observation_payload(obs)
        prompt = (
            "You control an agent in a small grid world. Choose exactly one action. "
            "Valid actions are UP, DOWN, LEFT, RIGHT, STAY. Use only the supplied "
            "observation. Return JSON only in the form {\"action\":\"UP\"}. Observation: "
            + json.dumps(observation, ensure_ascii=False)
        )
        started = time.perf_counter()
        try:
            envelope = chat_completion(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Return only a JSON object with one valid action."},
                    {"role": "user", "content": prompt},
                ],
                timeout=self.timeout,
                api_key=self.api_key,
            )
        except Exception as exc:
            self.error_events.append({"kind": type(exc).__name__, "status": "error"})
            raise
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        choice = envelope["choices"][0]
        message = choice.get("message", {})
        raw = message.get("content") if isinstance(message, dict) else None
        try:
            decoded = json.loads(raw) if isinstance(raw, str) else None
        except json.JSONDecodeError:
            decoded = None
        action_name = decoded.get("action") if isinstance(decoded, dict) else None
        usage = envelope.get("usage", {}) if isinstance(envelope.get("usage"), dict) else {}
        self.usage_events.append({
            "requested_model": self.model,
            "reported_model": envelope.get("model"),
            "provider": envelope.get("provider") or choice.get("provider"),
            "latency_ms": latency_ms,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "status": "success",
        })
        if isinstance(action_name, str):
            try:
                return int(Action[action_name.strip().upper()])
            except KeyError:
                pass
        self.invalid_response_count += 1
        return int(Action.STAY)

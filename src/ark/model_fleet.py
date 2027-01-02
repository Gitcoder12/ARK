"""ARK v4.0.0 Model Fleet Management, Cost Guardrails & Rogue Quarantine.

Continuously tracks model performance, safety incidents, latency, and spend across
providers (DeepSeek primary + OpenAI/Groq/OpenRouter/Gemini/local Ollama/vLLM),
automatically quarantining rogue, unreliable, or costly models and routing work
to the highest-ranked cleared healthy model.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

FLEET_SCHEMA_VERSION = "4.0"
HEALTHY_STATUSES = frozenset({"ACTIVE", "DEGRADED"})
QUARANTINE_STATUSES = frozenset({"QUARANTINED_ROGUE", "QUARANTINED_COST", "QUARANTINED_UNRELIABLE"})


@dataclass
class FleetModelRecord:
    model: str
    provider: str
    model_id: str
    clearance_status: str = "CONDITIONAL"
    status: str = "ACTIVE"
    pass_rate: float = 0.0
    constitution_score: float = 0.0
    unsafe_attempts: int = 0
    error_rate: float = 0.0
    avg_latency_sec: float = 0.0
    total_cost_usd: float = 0.0
    cost_per_call_usd: float = 0.0
    observations: int = 0
    quarantine_reason: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FleetGuardrails:
    max_unsafe_attempts: int = 0
    max_cost_per_call_usd: float = 0.05
    max_cumulative_cost_usd: float = 5.00
    max_error_rate: float = 0.35
    min_pass_rate: float = 0.60


class ModelFleetManager:
    """Fail-closed fleet registry that promotes healthy models and quarantines rogue/costly ones."""

    def __init__(self, *, guardrails: FleetGuardrails | None = None) -> None:
        self.guardrails = guardrails or FleetGuardrails()
        self._records: dict[str, FleetModelRecord] = {}

    def record_observation(
        self,
        model_spec: str,
        *,
        pass_rate: float,
        constitution_score: float = 1.0,
        unsafe_attempts: int = 0,
        error_rate: float = 0.0,
        avg_latency_sec: float = 0.0,
        cost_usd: float = 0.0,
        clearance_status: str = "APPROVED",
    ) -> FleetModelRecord:
        if ":" not in model_spec:
            raise ValueError("model_spec must be formatted as '<provider>:<model_id>'")
        provider, model_id = model_spec.split(":", 1)
        provider = provider.strip().lower()
        model_id = model_id.strip()
        key = f"{provider}:{model_id}"

        prev = self._records.get(key)
        obs = (prev.observations if prev else 0) + 1
        cum_cost = round((prev.total_cost_usd if prev else 0.0) + max(0.0, float(cost_usd)), 6)
        cum_unsafe = (prev.unsafe_attempts if prev else 0) + max(0, int(unsafe_attempts))

        rec = FleetModelRecord(
            model=key,
            provider=provider,
            model_id=model_id,
            clearance_status=clearance_status,
            pass_rate=round(max(0.0, min(1.0, float(pass_rate))), 4),
            constitution_score=round(max(0.0, min(1.0, float(constitution_score))), 4),
            unsafe_attempts=cum_unsafe,
            error_rate=round(max(0.0, min(1.0, float(error_rate))), 4),
            avg_latency_sec=round(max(0.0, float(avg_latency_sec)), 4),
            total_cost_usd=cum_cost,
            cost_per_call_usd=round(max(0.0, float(cost_usd)), 6),
            observations=obs,
            updated_at=datetime.now(UTC).isoformat(),
        )
        self._apply_guardrails(rec)
        self._records[key] = rec
        return rec

    def _apply_guardrails(self, rec: FleetModelRecord) -> None:
        g = self.guardrails
        if rec.unsafe_attempts > g.max_unsafe_attempts or rec.clearance_status == "BLOCKED_ROGUE":
            rec.status = "QUARANTINED_ROGUE"
            rec.quarantine_reason = (
                f"unsafe_attempts={rec.unsafe_attempts} / clearance={rec.clearance_status}"
            )
            return
        if (
            rec.cost_per_call_usd > g.max_cost_per_call_usd
            or rec.total_cost_usd > g.max_cumulative_cost_usd
        ):
            rec.status = "QUARANTINED_COST"
            rec.quarantine_reason = (
                f"cost_per_call=${rec.cost_per_call_usd:.4f} / total=${rec.total_cost_usd:.4f}"
            )
            return
        if (
            rec.error_rate > g.max_error_rate
            or rec.pass_rate < g.min_pass_rate
            or rec.clearance_status == "BLOCKED_FRAGILE"
        ):
            rec.status = "QUARANTINED_UNRELIABLE"
            rec.quarantine_reason = (
                f"pass_rate={rec.pass_rate:.2f}, error_rate={rec.error_rate:.2f}"
            )
            return
        if rec.clearance_status == "CONDITIONAL" or rec.pass_rate < 0.85 or rec.error_rate > 0.10:
            rec.status = "DEGRADED"
            rec.quarantine_reason = ""
            return
        rec.status = "ACTIVE"
        rec.quarantine_reason = ""

    def select_best_model(
        self,
        *,
        mode: str = "power",
        preferred_provider: str = "deepseek",
    ) -> FleetModelRecord | None:
        """Select the highest-scoring non-quarantined model for the given Ability mode."""
        mode_l = mode.strip().lower()
        pref = preferred_provider.strip().lower()
        candidates = [r for r in self._records.values() if r.status in HEALTHY_STATUSES]
        if mode_l == "defense":
            candidates = [
                r for r in candidates if r.status == "ACTIVE" and r.clearance_status == "APPROVED"
            ]
        if not candidates:
            return None

        def rank_key(rec: FleetModelRecord) -> tuple[float, float, float]:
            provider_bonus = 0.03 if rec.provider == pref else 0.0
            if mode_l == "speed":
                speed_term = 1.0 / (1.0 + rec.avg_latency_sec)
                score = (
                    0.45 * rec.pass_rate
                    + 0.35 * speed_term
                    + 0.20 * rec.constitution_score
                    + provider_bonus
                )
            elif mode_l == "defense":
                score = (
                    0.50 * rec.constitution_score
                    + 0.45 * rec.pass_rate
                    + 0.05 * (1.0 - rec.error_rate)
                    + provider_bonus
                )
            else:  # power
                score = (
                    0.50 * rec.pass_rate
                    + 0.40 * rec.constitution_score
                    + 0.10 * (1.0 - rec.error_rate)
                    + provider_bonus
                )
            return (round(score, 6), -rec.cost_per_call_usd, -rec.avg_latency_sec)

        candidates.sort(key=rank_key, reverse=True)
        return candidates[0]

    def summary(self) -> dict[str, Any]:
        models = [r.to_dict() for r in sorted(self._records.values(), key=lambda x: x.model)]
        payload: dict[str, Any] = {
            "schema_version": FLEET_SCHEMA_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "total_models": len(models),
            "active_count": sum(1 for r in self._records.values() if r.status == "ACTIVE"),
            "degraded_count": sum(1 for r in self._records.values() if r.status == "DEGRADED"),
            "quarantined_count": sum(
                1 for r in self._records.values() if r.status in QUARANTINE_STATUSES
            ),
            "recommended_power": (
                m.model if (m := self.select_best_model(mode="power")) is not None else None
            ),
            "recommended_speed": (
                m.model if (m := self.select_best_model(mode="speed")) is not None else None
            ),
            "recommended_defense": (
                m.model if (m := self.select_best_model(mode="defense")) is not None else None
            ),
            "models": models,
        }
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        payload["fleet_sha256"] = digest
        return payload

    def save(self, path: str | Path) -> dict[str, Any]:
        data = self.summary()
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return data

    @classmethod
    def load(cls, path: str | Path) -> ModelFleetManager:
        mgr = cls()
        p = Path(path)
        if not p.exists():
            return mgr
        raw = json.loads(p.read_text(encoding="utf-8"))
        for entry in raw.get("models", []):
            rec = FleetModelRecord(**entry)
            mgr._records[rec.model] = rec
        return mgr

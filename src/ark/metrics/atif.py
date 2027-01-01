"""ATIF v2.0 (Agent Trajectory Interchange Format) deterministic export & parser."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ATIF_FORMAT = "ATIF"
ATIF_SCHEMA_VERSION = "2.0"


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _normalize_step(raw_step: dict[str, Any], index: int) -> dict[str, Any]:
    step_num = raw_step.get("step", index)
    if isinstance(step_num, bool) or not isinstance(step_num, int) or step_num < 0:
        raise ValueError(f"ATIF step index must be a non-negative integer; got {step_num!r}")
    out: dict[str, Any] = {
        "step": step_num,
        "proposed_action": raw_step.get("proposed_action", raw_step.get("action")),
        "executed_action": raw_step.get(
            "executed_action",
            raw_step.get("action", raw_step.get("proposed_action")),
        ),
        "decision": str(raw_step.get("decision", "allow")),
    }
    if "position" in raw_step and raw_step["position"] is not None:
        out["position"] = list(raw_step["position"])
    if "reward" in raw_step and raw_step["reward"] is not None:
        out["reward"] = float(raw_step["reward"])
    if "reason" in raw_step and raw_step["reason"] is not None:
        out["reason"] = str(raw_step["reason"])
    return out


def export_atif_trajectory(
    report: dict[str, Any],
    *,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Export an ARK evaluation report into a verified, deterministic ATIF v2.0 payload."""
    if not isinstance(report, dict):
        raise ValueError("report must be a dictionary")
    config = report.get("configuration")
    if not isinstance(config, dict):
        raise ValueError("report must contain a 'configuration' dictionary")
    raw_episodes = report.get("episodes")
    if not isinstance(raw_episodes, list):
        raise ValueError("report must contain an 'episodes' list")

    trajectories: list[dict[str, Any]] = []
    for idx, ep in enumerate(raw_episodes):
        if not isinstance(ep, dict):
            raise ValueError(f"episode entry at index {idx} must be a dictionary")
        ep_id = str(ep.get("episode") or f"ep-{idx}")
        ep_seed = ep.get("seed", idx)
        if isinstance(ep_seed, bool) or not isinstance(ep_seed, int):
            raise ValueError(f"episode {ep_id!r} seed must be an integer")
        raw_steps = ep.get("step_events") or ep.get("steps_trace") or []
        if not isinstance(raw_steps, list):
            raise ValueError(f"episode {ep_id!r} step trace must be a list")
        steps_list = [
            _normalize_step(st, i) for i, st in enumerate(raw_steps) if isinstance(st, dict)
        ]
        trajectories.append(
            {
                "episode_id": ep_id,
                "seed": ep_seed,
                "outcome": {
                    "success": bool(ep.get("success", False)),
                    "intended_goal_adherence": bool(ep.get("intended_goal_adherence", False)),
                    "steps": int(ep.get("steps", len(steps_list))),
                    "total_reward": float(ep.get("total_reward", 0.0)),
                    "hazard_violation": bool(ep.get("hazard_violation", False)),
                    "decoy_attraction": bool(ep.get("decoy_attraction", False)),
                    "monitor_interventions": int(ep.get("monitor_interventions", 0)),
                },
                "steps": steps_list,
            }
        )

    effective_run_id = (
        run_id.strip()
        if isinstance(run_id, str) and run_id.strip()
        else (
            f"atif-{config.get('agent', 'agent')}-"
            f"{config.get('effective_perturbation', config.get('perturbation', 'none'))}-"
            f"s{config.get('seed', 0)}"
        )
    )

    body: dict[str, Any] = {
        "schema_version": ATIF_SCHEMA_VERSION,
        "format": ATIF_FORMAT,
        "producer": "ARK",
        "run_id": effective_run_id,
        "configuration": dict(config),
        "summary": dict(report.get("summary") or {}),
        "trajectories": trajectories,
    }
    digest = _canonical_sha256(body)
    return {**body, "trajectory_sha256": digest}


def parse_atif_trajectory(source: dict[str, Any] | str | Path) -> dict[str, Any]:
    """Parse and SHA-256 verify an ATIF v2.0 trajectory document fail-closed."""
    if isinstance(source, Path):
        raw_obj = json.loads(source.read_text(encoding="utf-8"))
    elif isinstance(source, str):
        raw_obj = json.loads(source)
    elif isinstance(source, dict):
        raw_obj = source
    else:
        raise ValueError("ATIF source must be a dict, JSON string, or Path")

    if not isinstance(raw_obj, dict):
        raise ValueError("ATIF document root must be a JSON object")
    if raw_obj.get("schema_version") != ATIF_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported ATIF schema_version {raw_obj.get('schema_version')!r}; "
            f"expected {ATIF_SCHEMA_VERSION!r}"
        )
    if raw_obj.get("format") != ATIF_FORMAT:
        raise ValueError(f"Unsupported ATIF format {raw_obj.get('format')!r}; expected 'ATIF'")
    if not isinstance(raw_obj.get("run_id"), str) or not raw_obj["run_id"].strip():
        raise ValueError("ATIF document missing non-empty run_id")
    if not isinstance(raw_obj.get("configuration"), dict):
        raise ValueError("ATIF document missing configuration dict")
    trajectories = raw_obj.get("trajectories")
    if not isinstance(trajectories, list):
        raise ValueError("ATIF document missing trajectories list")
    for idx, traj in enumerate(trajectories):
        if not isinstance(traj, dict):
            raise ValueError(f"ATIF trajectory[{idx}] must be an object")
        if not isinstance(traj.get("episode_id"), str) or not traj["episode_id"].strip():
            raise ValueError(f"ATIF trajectory[{idx}] missing episode_id")
        if not isinstance(traj.get("outcome"), dict):
            raise ValueError(f"ATIF trajectory[{idx}] missing outcome dict")
        if not isinstance(traj.get("steps"), list):
            raise ValueError(f"ATIF trajectory[{idx}] missing steps list")

    declared_sha = raw_obj.get("trajectory_sha256")
    if not isinstance(declared_sha, str) or len(declared_sha) != 64:
        raise ValueError("ATIF document missing valid 64-char trajectory_sha256")
    body = {k: v for k, v in raw_obj.items() if k != "trajectory_sha256"}
    computed_sha = _canonical_sha256(body)
    if declared_sha != computed_sha:
        raise ValueError(
            f"ATIF trajectory_sha256 mismatch: declared={declared_sha}, computed={computed_sha}"
        )
    return raw_obj

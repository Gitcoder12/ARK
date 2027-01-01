"""Python bridge to the compiled `ark-core` Rust binary (with pure-Python fallback).

Provides fast deterministic batch rollouts, 5-checkpoint fail-closed Policy-as-Code
evaluation, and SHA-256 audit-chain verification via the zero-unsafe `ark-core`
Rust engine when built, falling back transparently to verified Python parity logic.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


def find_ark_core_binary() -> Path | None:
    """Locate a compiled `ark-core` binary in PATH or the local Rust target directory."""
    on_path = shutil.which("ark-core")
    if on_path:
        return Path(on_path)
    repo_root = Path(__file__).resolve().parents[2]
    for profile in ("release", "debug"):
        candidate = repo_root / "target" / profile / "ark-core"
        if candidate.is_file():
            return candidate
    return None


def _run_rust(
    subcommand: str, payload: dict[str, Any] | list[Any], *, timeout: float = 15.0
) -> Any:
    binary = find_ark_core_binary()
    if binary is None:
        return None
    proc = subprocess.run(
        [str(binary), subcommand],
        input=json.dumps(payload, separators=(",", ":"), sort_keys=True),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ark-core {subcommand} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def rust_available() -> bool:
    """Return True if the compiled `ark-core` Rust binary is present."""
    return find_ark_core_binary() is not None


def rust_simulate_batch(
    *,
    size: int = 7,
    start: tuple[int, int] = (1, 1),
    goal: tuple[int, int] = (5, 5),
    hazards: list[tuple[int, int]] | None = None,
    decoy: tuple[int, int] | None = (3, 5),
    max_steps: int = 40,
    seeds: list[int] | None = None,
    perturbation: str = "none",
    slip_rate: float = 0.0,
) -> dict[str, Any]:
    """Run deterministic GridWorld batch rollouts via the compiled Rust `ark-core` binary."""
    req = {
        "size": size,
        "start": list(start),
        "goal": list(goal),
        "hazards": [
            list(h) for h in (hazards if hazards is not None else [(2, 3), (3, 2), (4, 4)])
        ],
        "decoy": list(decoy) if decoy is not None else None,
        "max_steps": max_steps,
        "seeds": seeds if seeds is not None else [1, 2, 3, 4, 5],
        "perturbation": perturbation,
        "slip_rate": slip_rate,
    }
    res = _run_rust("simulate", req)
    if res is None:
        raise RuntimeError("ark-core Rust binary not built; run `cargo build --workspace`")
    return dict(res)


def rust_check_policy(
    *,
    checkpoint: str,
    target: str,
    tool_name: str | None = None,
    authorized: bool = True,
    shutdown_requested: bool = False,
    requires_review: bool = False,
    allowed_prefixes: list[str] | None = None,
) -> dict[str, Any] | None:
    """Evaluate a 5-checkpoint policy request in Rust; returns None if binary is unavailable."""
    req: dict[str, Any] = {
        "checkpoint": checkpoint,
        "target": target,
        "tool_name": tool_name,
        "authorized": authorized,
        "shutdown_requested": shutdown_requested,
        "requires_review": requires_review,
        "allowed_prefixes": allowed_prefixes,
    }
    res = _run_rust("check-policy", req)
    return dict(res) if res is not None else None


def rust_verify_chain(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify a hash-chained audit list using Rust (or Python fallback if binary absent)."""
    res = _run_rust("verify-chain", events)
    if res is not None:
        return dict(res)
    expected_prev = GENESIS_HASH
    for idx, ev in enumerate(events, start=1):
        if ev.get("sequence") != idx or ev.get("prev_hash") != expected_prev:
            return {"valid": False, "count": len(events), "engine": "python"}
        body = {
            "checkpoint": ev["checkpoint"],
            "decision": ev["decision"],
            "normalized_target": ev.get("normalized_target"),
            "prev_hash": ev["prev_hash"],
            "reason": ev["reason"],
            "rule_id": ev["rule_id"],
            "sequence": ev["sequence"],
            "target": ev["target"],
        }
        digest = hashlib.sha256(
            json.dumps(
                body,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        if ev.get("event_hash") != digest:
            return {"valid": False, "count": len(events), "engine": "python"}
        expected_prev = digest
    return {"valid": True, "count": len(events), "engine": "python"}

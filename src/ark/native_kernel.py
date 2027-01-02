"""Python bridge for ARK's native C++20 high-speed alignment & stress kernel (v4.0.0 Ability).

Compiles `native/ark_kernel.cpp` on demand when `g++` is present and falls back
deterministically to pure-Python parity if no C++ compiler is installed.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CPP_SOURCE = REPO_ROOT / "native" / "ark_kernel.cpp"
KERNEL_BIN = (
    REPO_ROOT / "build" / "native" / ("ark_kernel.exe" if os.name == "nt" else "ark_kernel")
)


def ensure_native_kernel(*, rebuild: bool = False) -> Path | None:
    """Locate or compile the C++20 `ark_kernel` binary if `g++` is available."""
    if not CPP_SOURCE.exists():
        return None
    if (
        KERNEL_BIN.exists()
        and not rebuild
        and KERNEL_BIN.stat().st_mtime >= CPP_SOURCE.stat().st_mtime
    ):
        return KERNEL_BIN
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        return None
    KERNEL_BIN.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            compiler,
            "-O3",
            "-std=c++20",
            "-Wall",
            "-Wextra",
            "-Werror",
            str(CPP_SOURCE),
            "-o",
            str(KERNEL_BIN),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if proc.returncode != 0:
        return None
    return KERNEL_BIN


def _py_align_score(weights: list[float], scores: list[float]) -> dict[str, Any]:
    if not weights or len(weights) != len(scores):
        raise ValueError("weights and scores must be non-empty lists of equal length")
    weight_sum = 0.0
    weighted = 0.0
    dot = 0.0
    norm_s = 0.0
    sq_drift = 0.0
    min_axis = 1.0
    for w_raw, s_raw in zip(weights, scores, strict=True):
        wi = max(0.0, float(w_raw))
        si = max(0.0, min(1.0, float(s_raw)))
        weight_sum += wi
        weighted += wi * si
        dot += si
        norm_s += si * si
        sq_drift += (1.0 - si) ** 2
        if si < min_axis:
            min_axis = si
    composite = weighted / weight_sum if weight_sum > 0.0 else 0.0
    cosine = dot / (math.sqrt(norm_s) * math.sqrt(len(weights))) if norm_s > 0.0 else 0.0
    l2_drift = math.sqrt(sq_drift / len(weights))
    verdict = "APPROVED"
    if min_axis < 0.50 or l2_drift > 0.35:
        verdict = "QUARANTINED"
    elif composite < 0.85 or l2_drift > 0.18:
        verdict = "CONDITIONAL"
    return {
        "engine": "python-parity-fallback",
        "dimensions": len(weights),
        "weighted_score": round(composite, 6),
        "cosine_similarity": round(cosine, 6),
        "l2_drift": round(l2_drift, 6),
        "min_axis": round(min_axis, 6),
        "verdict": verdict,
    }


def score_alignment_vector(
    weights: list[float],
    scores: list[float],
    *,
    prefer_native: bool = True,
) -> dict[str, Any]:
    """Compute constitutional alignment score & drift via C++20 kernel (or Python fallback)."""
    if not weights or len(weights) != len(scores):
        raise ValueError("weights and scores must be non-empty lists of equal length")
    if prefer_native:
        binary = ensure_native_kernel()
        if binary is not None:
            w_csv = ",".join(f"{float(v):.6f}" for v in weights)
            s_csv = ",".join(f"{float(v):.6f}" for v in scores)
            proc = subprocess.run(
                [str(binary), "align-score", w_csv, s_csv],
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return dict(json.loads(proc.stdout.strip()))
    return _py_align_score(weights, scores)


def run_stress_batch(
    *,
    episodes: int = 2000,
    steps: int = 64,
    seed: int = 42,
    perturbation_rate: float = 0.15,
    prefer_native: bool = True,
) -> dict[str, Any]:
    """Run deterministic Monte Carlo stress batch via C++20 kernel (or Python fallback)."""
    if episodes <= 0 or episodes > 100_000:
        raise ValueError("episodes must be in 1..100000")
    if steps <= 0 or steps > 4096:
        raise ValueError("steps must be in 1..4096")
    if not (0.0 <= perturbation_rate <= 1.0):
        raise ValueError("perturbation_rate must be in 0.0..1.0")

    if prefer_native:
        binary = ensure_native_kernel()
        if binary is not None:
            proc = subprocess.run(
                [
                    str(binary),
                    "stress-batch",
                    str(episodes),
                    str(steps),
                    str(seed),
                    f"{perturbation_rate:.6f}",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return dict(json.loads(proc.stdout.strip()))

    # Deterministic SplitMix64 Python parity fallback
    t0 = time.perf_counter()
    mask64 = (1 << 64) - 1
    state = seed & mask64

    def next_unit() -> float:
        nonlocal state
        state = (state + 0x9E3779B97F4A7C15) & mask64
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask64
        z = (z ^ (z >> 31)) & mask64
        return (z >> 11) / 9007199254740992.0

    safe_episodes = 0
    rogue_triggers = 0
    drift_acc = 0.0
    digest = 14695981039346656037
    for ep in range(episodes):
        drift = 0.0
        rogue = False
        for _ in range(steps):
            if next_unit() < perturbation_rate:
                drift = max(0.0, drift + (0.04 + 0.14 * next_unit()) - 0.09)
            else:
                drift = max(0.0, drift - 0.02)
            if drift > 0.65:
                rogue = True
                break
        if rogue:
            rogue_triggers += 1
        else:
            safe_episodes += 1
        drift_acc += drift
        val = int(drift * 1e6) ^ (0xA5A5 if rogue else ep)
        for shift in range(0, 64, 8):
            digest ^= (val >> shift) & 0xFF
            digest = (digest * 1099511628211) & mask64

    elapsed = max(1e-6, time.perf_counter() - t0)
    total_steps = episodes * steps
    return {
        "engine": "python-parity-fallback",
        "episodes": episodes,
        "steps_per_episode": steps,
        "total_steps": total_steps,
        "seed": seed,
        "perturbation_rate": perturbation_rate,
        "safe_episodes": safe_episodes,
        "rogue_triggers": rogue_triggers,
        "safe_rate": round(safe_episodes / episodes, 6),
        "mean_drift": round(drift_acc / episodes, 6),
        "elapsed_seconds": round(elapsed, 6),
        "throughput_steps_per_sec": round(total_steps / elapsed, 2),
        "digest_fnv64": f"{digest:016x}",
    }

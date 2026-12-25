"""Logit-lens residual stream projection trajectories."""

from __future__ import annotations

from typing import Any

from ark.interp.hooks import ActivationCache
from ark.interp.synthetic_transformer import TinyTransformer


def compute_logit_lens(
    model: TinyTransformer,
    cache: ActivationCache,
    *,
    target_token: int,
    foil_token: int,
    position: int = -1,
) -> list[dict[str, Any]]:
    """Project each cached residual-stream state through W_U to track logit-diff emergence."""
    trajectory: list[dict[str, Any]] = []
    stages = ["blocks.0.hook_resid_pre"] + [
        f"blocks.{layer}.hook_resid_post" for layer in range(model.n_layers)
    ]
    for stage in stages:
        resid = cache.get(stage)
        logits = resid[position] @ model.W_U
        target_logit = float(logits[target_token])
        foil_logit = float(logits[foil_token])
        trajectory.append(
            {
                "stage": stage,
                "target_logit": round(target_logit, 6),
                "foil_logit": round(foil_logit, 6),
                "logit_diff": round(target_logit - foil_logit, 6),
            }
        )
    return trajectory

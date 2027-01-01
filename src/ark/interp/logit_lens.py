"""Logit-lens residual stream projection trajectories."""

from __future__ import annotations

from typing import Any

import numpy as np

from ark.interp.hooks import ActivationCache
from ark.interp.synthetic_transformer import TinyTransformer, _softmax, _validate_token_id


def compute_logit_lens(
    model: TinyTransformer,
    cache: ActivationCache,
    *,
    target_token: int,
    foil_token: int,
    position: int = -1,
) -> list[dict[str, Any]]:
    """Project each cached residual-stream state through W_U to track logit-diff emergence."""
    tgt = _validate_token_id(target_token, model.vocab_size, "target_token")
    foil = _validate_token_id(foil_token, model.vocab_size, "foil_token")
    if tgt == foil:
        raise ValueError("target_token and foil_token must be distinct")
    if isinstance(position, bool) or not isinstance(position, int):
        raise ValueError("position must be a non-bool integer")

    trajectory: list[dict[str, Any]] = []
    stages = ["blocks.0.hook_resid_pre"] + [
        f"blocks.{layer}.hook_resid_post" for layer in range(model.n_layers)
    ]
    for stage in stages:
        resid = cache.get(stage)
        seq_len = int(resid.shape[0])
        if position < -seq_len or position >= seq_len:
            raise ValueError(
                f"position={position} out of bounds for sequence length {seq_len}"
            )
        logits = resid[position] @ model.W_U
        probs = _softmax(logits, axis=-1)
        target_logit = float(logits[tgt])
        foil_logit = float(logits[foil])
        # 1-indexed rank (1 = highest logit; ties share upper rank)
        target_rank = int(np.sum(logits > target_logit)) + 1
        trajectory.append(
            {
                "stage": stage,
                "target_logit": round(target_logit, 6),
                "foil_logit": round(foil_logit, 6),
                "logit_diff": round(target_logit - foil_logit, 6),
                "target_prob": round(float(probs[tgt]), 6),
                "foil_prob": round(float(probs[foil]), 6),
                "target_rank": target_rank,
            }
        )
    return trajectory

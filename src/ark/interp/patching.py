"""Causal activation patching (denoising & noising) with random-head control baseline."""

from __future__ import annotations

from typing import Any

import numpy as np

from ark.interp.hooks import ActivationCache
from ark.interp.synthetic_transformer import TinyTransformer


def _logit_diff(logits: np.ndarray, target_token: int, foil_token: int) -> float:
    return float(logits[-1, target_token] - logits[-1, foil_token])


def run_causal_activation_patching(
    model: TinyTransformer,
    *,
    clean_tokens: list[int],
    corrupted_tokens: list[int],
    target_token: int,
    foil_token: int,
    mode: str = "denoising",
) -> dict[str, Any]:
    """Patch per-head activations between clean and corrupted runs with control baseline.

    In `denoising` mode, starts from the corrupted run and patches in clean head outputs,
    measuring normalized recovery toward the clean logit difference:
        recovery = (patched_ld - corrupted_ld) / (clean_ld - corrupted_ld).
    In `noising` mode, starts from the clean run and patches in corrupted head outputs,
    measuring normalized disruption:
        disruption = (clean_ld - patched_ld) / (clean_ld - corrupted_ld).
    """
    if mode not in {"denoising", "noising"}:
        raise ValueError("mode must be 'denoising' or 'noising'")

    clean_cache = ActivationCache()
    corrupted_cache = ActivationCache()
    clean_logits = model.forward(clean_tokens, cache=clean_cache)
    corrupted_logits = model.forward(corrupted_tokens, cache=corrupted_cache)

    clean_ld = _logit_diff(clean_logits, target_token, foil_token)
    corrupted_ld = _logit_diff(corrupted_logits, target_token, foil_token)
    denom = clean_ld - corrupted_ld
    if abs(denom) < 1e-9:
        raise ValueError("Clean and corrupted runs have identical logit difference; cannot patch")

    head_results: list[dict[str, Any]] = []
    for layer in range(model.n_layers):
        for head in range(model.n_heads):
            key = f"blocks.{layer}.attn.head_{head}.hook_out"
            donor = clean_cache.get(key) if mode == "denoising" else corrupted_cache.get(key)

            def _patch_fn(
                cur_layer: int,
                cur_head: int,
                out: np.ndarray,
                _target_l: int = layer,
                _target_h: int = head,
                _donor: np.ndarray = donor,
            ) -> np.ndarray:
                if cur_layer == _target_l and cur_head == _target_h:
                    return _donor
                return out

            base_tokens = corrupted_tokens if mode == "denoising" else clean_tokens
            patched_logits = model.forward(base_tokens, head_hook=_patch_fn)
            patched_ld = _logit_diff(patched_logits, target_token, foil_token)
            effect = (
                (patched_ld - corrupted_ld) / denom
                if mode == "denoising"
                else (clean_ld - patched_ld) / denom
            )
            head_results.append(
                {
                    "layer": layer,
                    "head": head,
                    "patched_logit_diff": round(patched_ld, 6),
                    "normalized_effect": round(float(effect), 6),
                }
            )

    effects = [row["normalized_effect"] for row in head_results]
    ranked = sorted(head_results, key=lambda r: -abs(r["normalized_effect"]))
    top = ranked[0]
    other_effects = [
        r["normalized_effect"]
        for r in head_results
        if not (r["layer"] == top["layer"] and r["head"] == top["head"])
    ]
    control_mean = float(np.mean(other_effects)) if other_effects else 0.0

    return {
        "schema_version": "1.0",
        "experiment_type": "mechanistic_interp",
        "mode": mode,
        "clean_logit_diff": round(clean_ld, 6),
        "corrupted_logit_diff": round(corrupted_ld, 6),
        "top_head": top,
        "non_top_control_mean_effect": round(control_mean, 6),
        "mean_all_heads_effect": round(float(np.mean(effects)), 6),
        "heads": head_results,
        "cache_shapes": clean_cache.shapes(),
    }

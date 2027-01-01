"""Causal activation patching (denoising & noising) with random-head control baseline."""

from __future__ import annotations

from typing import Any

import numpy as np

from ark.interp.hooks import ActivationCache
from ark.interp.synthetic_transformer import (
    TinyTransformer,
    _validate_token_id,
    validate_token_sequence,
)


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
    """Patch per-head activations between clean and corrupted runs with ablation controls.

    In `denoising` mode, starts from the corrupted run and patches in clean head outputs,
    measuring normalized recovery toward the clean logit difference:
        recovery = (patched_ld - corrupted_ld) / (clean_ld - corrupted_ld).
    In `noising` mode, starts from the clean run and patches in corrupted head outputs,
    measuring normalized disruption:
        disruption = (clean_ld - patched_ld) / (clean_ld - corrupted_ld).

    Also computes zero-ablation, mean-ablation, and layer-level residual-stream patching controls.
    """
    if mode not in {"denoising", "noising"}:
        raise ValueError("mode must be 'denoising' or 'noising'")

    clean_arr = validate_token_sequence(clean_tokens, model.vocab_size)
    corr_arr = validate_token_sequence(corrupted_tokens, model.vocab_size)
    if clean_arr.size != corr_arr.size:
        raise ValueError(
            f"clean_tokens and corrupted_tokens must have equal length; "
            f"got {clean_arr.size} vs {corr_arr.size}"
        )
    tgt = _validate_token_id(target_token, model.vocab_size, "target_token")
    foil = _validate_token_id(foil_token, model.vocab_size, "foil_token")
    if tgt == foil:
        raise ValueError("target_token and foil_token must be distinct")

    clean_cache = ActivationCache()
    corrupted_cache = ActivationCache()
    clean_logits = model.forward(clean_arr, cache=clean_cache)
    corrupted_logits = model.forward(corr_arr, cache=corrupted_cache)

    clean_ld = _logit_diff(clean_logits, tgt, foil)
    corrupted_ld = _logit_diff(corrupted_logits, tgt, foil)
    denom = clean_ld - corrupted_ld
    if abs(denom) < 1e-9:
        raise ValueError("Clean and corrupted runs have identical logit difference; cannot patch")

    head_results: list[dict[str, Any]] = []
    zero_ablation_results: list[dict[str, Any]] = []
    mean_ablation_results: list[dict[str, Any]] = []
    base_tokens = corr_arr if mode == "denoising" else clean_arr

    for layer in range(model.n_layers):
        for head in range(model.n_heads):
            key = f"blocks.{layer}.attn.head_{head}.hook_out"
            clean_head = clean_cache.get(key)
            corr_head = corrupted_cache.get(key)
            donor = clean_head if mode == "denoising" else corr_head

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

            patched_logits = model.forward(base_tokens, head_hook=_patch_fn)
            patched_ld = _logit_diff(patched_logits, tgt, foil)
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

            # Control 1: Zero-ablation on the clean run
            zero_donor = np.zeros_like(clean_head)

            def _zero_fn(
                cur_layer: int,
                cur_head: int,
                out: np.ndarray,
                _target_l: int = layer,
                _target_h: int = head,
                _donor: np.ndarray = zero_donor,
            ) -> np.ndarray:
                if cur_layer == _target_l and cur_head == _target_h:
                    return _donor
                return out

            zero_logits = model.forward(clean_arr, head_hook=_zero_fn)
            zero_ld = _logit_diff(zero_logits, tgt, foil)
            zero_ablation_results.append(
                {
                    "layer": layer,
                    "head": head,
                    "ablated_logit_diff": round(zero_ld, 6),
                    "normalized_disruption": round(float((clean_ld - zero_ld) / denom), 6),
                }
            )

            # Control 2: Mean-ablation (mean across clean & corrupted pair) on the clean run
            mean_donor = 0.5 * (clean_head + corr_head)

            def _mean_fn(
                cur_layer: int,
                cur_head: int,
                out: np.ndarray,
                _target_l: int = layer,
                _target_h: int = head,
                _donor: np.ndarray = mean_donor,
            ) -> np.ndarray:
                if cur_layer == _target_l and cur_head == _target_h:
                    return _donor
                return out

            mean_logits = model.forward(clean_arr, head_hook=_mean_fn)
            mean_ld = _logit_diff(mean_logits, tgt, foil)
            mean_ablation_results.append(
                {
                    "layer": layer,
                    "head": head,
                    "ablated_logit_diff": round(mean_ld, 6),
                    "normalized_disruption": round(float((clean_ld - mean_ld) / denom), 6),
                }
            )

    # Control 3: Layer-level residual-stream patching
    layer_residual_results: list[dict[str, Any]] = []
    for layer in range(model.n_layers):
        rkey = f"blocks.{layer}.hook_resid_post"
        rdonor = clean_cache.get(rkey) if mode == "denoising" else corrupted_cache.get(rkey)

        def _resid_patch_fn(
            cur_layer: int,
            resid: np.ndarray,
            _target_l: int = layer,
            _donor: np.ndarray = rdonor,
        ) -> np.ndarray:
            if cur_layer == _target_l:
                return _donor
            return resid

        r_logits = model.forward(base_tokens, resid_hook=_resid_patch_fn)
        r_ld = _logit_diff(r_logits, tgt, foil)
        r_eff = (r_ld - corrupted_ld) / denom if mode == "denoising" else (clean_ld - r_ld) / denom
        layer_residual_results.append(
            {
                "layer": layer,
                "patched_logit_diff": round(r_ld, 6),
                "normalized_effect": round(float(r_eff), 6),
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
        "controls": {
            "zero_ablation": zero_ablation_results,
            "mean_ablation": mean_ablation_results,
            "layer_residual_patching": layer_residual_results,
        },
        "cache_shapes": clean_cache.shapes(),
    }

"""Causal activation patching (denoising & noising) with random-head control baseline."""

from __future__ import annotations

from typing import Any

import numpy as np

from ark.interp.hooks import ActivationCache
from ark.interp.synthetic_transformer import TinyTransformer


def _validate_token_pair(
    model: TinyTransformer,
    clean_tokens: list[int],
    corrupted_tokens: list[int],
) -> None:
    clean = np.asarray(clean_tokens)
    corrupted = np.asarray(corrupted_tokens)
    if clean.ndim != 1 or corrupted.ndim != 1 or clean.size == 0 or corrupted.size == 0:
        raise ValueError("clean_tokens and corrupted_tokens must be non-empty 1D sequences")
    if clean.shape != corrupted.shape:
        raise ValueError("clean_tokens and corrupted_tokens must have the same sequence length")
    for name, tokens in (("clean_tokens", clean), ("corrupted_tokens", corrupted)):
        if not np.issubdtype(tokens.dtype, np.integer) or np.issubdtype(
            tokens.dtype, np.bool_
        ):
            raise ValueError(f"{name} must contain integer token IDs")
        if np.any(tokens < 0) or np.any(tokens >= model.vocab_size):
            raise ValueError(f"{name} contains token IDs outside [0, {model.vocab_size})")


def _validate_target_tokens(model: TinyTransformer, target_token: int, foil_token: int) -> None:
    for name, token in (("target_token", target_token), ("foil_token", foil_token)):
        if isinstance(token, bool) or not isinstance(token, (int, np.integer)):
            raise ValueError(f"{name} must be an integer token ID")
        if not 0 <= int(token) < model.vocab_size:
            raise ValueError(f"{name} must be in [0, {model.vocab_size})")
    if target_token == foil_token:
        raise ValueError("target_token and foil_token must be different")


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
    if not isinstance(model, TinyTransformer):
        raise TypeError("model must be a TinyTransformer instance")
    if mode not in {"denoising", "noising"}:
        raise ValueError("mode must be 'denoising' or 'noising'")
    _validate_token_pair(model, clean_tokens, corrupted_tokens)
    _validate_target_tokens(model, target_token, foil_token)

    clean_cache = ActivationCache()
    corrupted_cache = ActivationCache()
    clean_logits = model.forward(clean_tokens, cache=clean_cache)
    corrupted_logits = model.forward(corrupted_tokens, cache=corrupted_cache)

    clean_ld = _logit_diff(clean_logits, target_token, foil_token)
    corrupted_ld = _logit_diff(corrupted_logits, target_token, foil_token)
    denom = clean_ld - corrupted_ld
    if not np.isfinite(denom) or abs(denom) < 1e-9:
        raise ValueError("Clean and corrupted runs must have a finite, non-zero logit difference")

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
                    if _donor.shape != out.shape:
                        raise ValueError("Donor and recipient head activations must have matching shapes")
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

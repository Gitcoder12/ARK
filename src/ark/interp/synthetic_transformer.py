"""Transparent 2-layer synthetic NumPy causal transformer for CPU mechanistic interp tests."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from ark.interp.hooks import ActivationCache

HeadHook = Callable[[int, int, np.ndarray], np.ndarray]


def _softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    shifted = x - np.max(x, axis=axis, keepdims=True)
    exp_x = np.exp(shifted)
    return exp_x / np.sum(exp_x, axis=axis, keepdims=True)


class TinyTransformer:
    """Minimal 2-layer causal transformer supporting residual and per-head activation hooks."""

    def __init__(
        self,
        *,
        vocab_size: int = 16,
        d_model: int = 8,
        n_layers: int = 2,
        n_heads: int = 2,
        seed: int = 7,
    ) -> None:
        dimensions = {
            "vocab_size": vocab_size,
            "d_model": d_model,
            "n_layers": n_layers,
            "n_heads": n_heads,
        }
        for name, value in dimensions.items():
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if d_model % n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads")

        self.vocab_size = vocab_size
        self.d_model = d_model
        self.n_layers = n_layers
        self.n_heads = n_heads
        self.d_head = d_model // n_heads

        rng = np.random.default_rng(seed)
        scale = 0.08
        self.W_E = rng.normal(0.0, scale, size=(vocab_size, d_model))
        self.W_U = rng.normal(0.0, scale, size=(d_model, vocab_size))
        self.W_Q = rng.normal(0.0, scale, size=(n_layers, n_heads, d_model, self.d_head))
        self.W_K = rng.normal(0.0, scale, size=(n_layers, n_heads, d_model, self.d_head))
        self.W_V = rng.normal(0.0, scale, size=(n_layers, n_heads, d_model, self.d_head))
        self.W_O = rng.normal(0.0, scale, size=(n_layers, n_heads, self.d_head, d_model))

    @classmethod
    def with_planted_head(
        cls,
        *,
        planted_layer: int = 1,
        planted_head: int = 0,
        source_token: int = 2,
        corrupted_token: int = 3,
        target_token: int = 5,
        foil_token: int = 6,
    ) -> TinyTransformer:
        """Construct a 2-layer transformer where exactly one head routes source->target logit."""
        model = cls(vocab_size=16, d_model=8, n_layers=2, n_heads=2, seed=42)
        if not 0 <= planted_layer < model.n_layers:
            raise ValueError("planted_layer is outside the model's layer range")
        if not 0 <= planted_head < model.n_heads:
            raise ValueError("planted_head is outside the model's head range")
        token_values = {
            "source_token": source_token,
            "corrupted_token": corrupted_token,
            "target_token": target_token,
            "foil_token": foil_token,
        }
        for name, value in token_values.items():
            valid = isinstance(value, int) and not isinstance(value, bool)
            if not valid or not 0 <= value < model.vocab_size:
                raise ValueError(
                    f"{name} must be an integer token ID in [0, {model.vocab_size})"
                )
        if source_token == corrupted_token:
            raise ValueError("source_token and corrupted_token must be different")
        if target_token == foil_token:
            raise ValueError("target_token and foil_token must be different")

        model.W_E[:] = 0.0
        model.W_U[:] = 0.0
        model.W_Q[:] = 0.0
        model.W_K[:] = 0.0
        model.W_V[:] = 0.0
        model.W_O[:] = 0.0

        # Orthogonal token embeddings: dim 0 encodes signal token, dim 1 encodes query marker
        model.W_E[source_token, 0] = 2.0
        model.W_E[corrupted_token, 0] = -2.0
        model.W_E[1, 1] = 2.0  # query token at final position

        # Only (planted_layer, planted_head) attends from query to dim 0 and writes to dim 2
        model.W_Q[planted_layer, planted_head, 1, 0] = 2.0
        model.W_K[planted_layer, planted_head, 0, 0] = 0.0
        model.W_V[planted_layer, planted_head, 0, 0] = 2.0
        model.W_O[planted_layer, planted_head, 0, 2] = 2.0

        # Unembedding reads dim 2 exclusively for target vs foil logit difference
        model.W_U[2, target_token] = 2.0
        model.W_U[2, foil_token] = -2.0
        return model

    def forward(
        self,
        tokens: list[int] | np.ndarray,
        *,
        cache: ActivationCache | None = None,
        head_hook: HeadHook | None = None,
    ) -> np.ndarray:
        """Run a causal forward pass returning final-position logits of shape (seq, vocab)."""
        raw_tokens = np.asarray(tokens)
        if raw_tokens.ndim != 1 or raw_tokens.size == 0:
            raise ValueError("tokens must be a non-empty 1D integer sequence")
        if not np.issubdtype(raw_tokens.dtype, np.integer) or np.issubdtype(
            raw_tokens.dtype, np.bool_
        ):
            raise ValueError("tokens must contain integer token IDs")
        if np.any(raw_tokens < 0) or np.any(raw_tokens >= self.vocab_size):
            raise ValueError(f"token IDs must be in [0, {self.vocab_size})")
        tok_arr = raw_tokens.astype(int, copy=False)
        seq_len = int(tok_arr.size)
        resid = self.W_E[tok_arr].copy()  # (seq, d_model)
        if cache is not None:
            cache.record("blocks.0.hook_resid_pre", resid)

        causal_mask = np.triu(np.full((seq_len, seq_len), -1e9), k=1)

        for layer in range(self.n_layers):
            if cache is not None:
                cache.record(f"blocks.{layer}.hook_resid_pre", resid)
            layer_delta = np.zeros_like(resid)
            for head in range(self.n_heads):
                q = resid @ self.W_Q[layer, head]  # (seq, d_head)
                k = resid @ self.W_K[layer, head]  # (seq, d_head)
                v = resid @ self.W_V[layer, head]  # (seq, d_head)
                scores = (q @ k.T) / np.sqrt(float(self.d_head)) + causal_mask
                pattern = _softmax(scores, axis=-1)
                z = pattern @ v  # (seq, d_head)
                head_out = z @ self.W_O[layer, head]  # (seq, d_model)
                if head_hook is not None:
                    head_out = head_hook(layer, head, head_out)
                if cache is not None:
                    cache.record(f"blocks.{layer}.attn.head_{head}.hook_out", head_out)
                layer_delta += head_out
            resid = resid + layer_delta
            if cache is not None:
                cache.record(f"blocks.{layer}.hook_resid_post", resid)

        return resid @ self.W_U

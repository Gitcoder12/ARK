"""Transparent 2-layer synthetic NumPy causal transformer for CPU mechanistic interp tests."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from ark.interp.hooks import ActivationCache

HeadHook = Callable[[int, int, np.ndarray], np.ndarray]
ResidHook = Callable[[int, np.ndarray], np.ndarray]


def _validate_token_id(token: object, vocab_size: int, name: str = "token") -> int:
    if isinstance(token, bool) or not isinstance(token, (int, np.integer)):
        raise ValueError(f"{name} must be a non-bool integer; got {token!r}")
    tok = int(token)
    if not (0 <= tok < vocab_size):
        raise ValueError(f"{name}={tok} out of range [0, {vocab_size})")
    return tok


def validate_token_sequence(tokens: list[int] | np.ndarray, vocab_size: int) -> np.ndarray:
    """Validate a 1D non-empty sequence of non-bool integer token IDs in [0, vocab_size)."""
    if isinstance(tokens, np.ndarray):
        if tokens.ndim != 1 or tokens.size == 0:
            raise ValueError("tokens must be a non-empty 1D integer sequence")
        if tokens.dtype == np.bool_ or not np.issubdtype(tokens.dtype, np.integer):
            raise ValueError("tokens ndarray must have an integer (non-bool) dtype")
        if np.any(tokens < 0) or np.any(tokens >= vocab_size):
            raise ValueError(f"all token IDs must be in [0, {vocab_size})")
        return tokens.astype(int, copy=False)
    if not isinstance(tokens, (list, tuple)) or len(tokens) == 0:
        raise ValueError("tokens must be a non-empty 1D integer sequence")
    validated = [
        _validate_token_id(tok, vocab_size, name=f"tokens[{i}]")
        for i, tok in enumerate(tokens)
    ]
    return np.asarray(validated, dtype=int)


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
        dims = (vocab_size, d_model, n_layers, n_heads)
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in dims):
            raise ValueError("vocab_size, d_model, n_layers, and n_heads must be positive integers")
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
        vocab_size, n_layers, n_heads = 16, 2, 2
        if (
            isinstance(planted_layer, bool)
            or not isinstance(planted_layer, int)
            or not (0 <= planted_layer < n_layers)
        ):
            raise ValueError(f"planted_layer must be in [0, {n_layers})")
        if (
            isinstance(planted_head, bool)
            or not isinstance(planted_head, int)
            or not (0 <= planted_head < n_heads)
        ):
            raise ValueError(f"planted_head must be in [0, {n_heads})")
        src = _validate_token_id(source_token, vocab_size, "source_token")
        corr = _validate_token_id(corrupted_token, vocab_size, "corrupted_token")
        tgt = _validate_token_id(target_token, vocab_size, "target_token")
        foil = _validate_token_id(foil_token, vocab_size, "foil_token")
        if tgt == foil:
            raise ValueError("target_token and foil_token must be distinct")
        if src == corr:
            raise ValueError("source_token and corrupted_token must be distinct")
        if 1 in {src, corr}:
            raise ValueError("source_token and corrupted_token must not collide with query token 1")

        model = cls(vocab_size=vocab_size, d_model=8, n_layers=n_layers, n_heads=n_heads, seed=42)
        model.W_E[:] = 0.0
        model.W_U[:] = 0.0
        model.W_Q[:] = 0.0
        model.W_K[:] = 0.0
        model.W_V[:] = 0.0
        model.W_O[:] = 0.0

        # Orthogonal token embeddings: dim 0 encodes signal token, dim 1 encodes query marker
        model.W_E[src, 0] = 2.0
        model.W_E[corr, 0] = -2.0
        model.W_E[1, 1] = 2.0  # query token at final position

        # Only (planted_layer, planted_head) attends from query to dim 0 and writes to dim 2
        model.W_Q[planted_layer, planted_head, 1, 0] = 2.0
        model.W_K[planted_layer, planted_head, 0, 0] = 0.0
        model.W_V[planted_layer, planted_head, 0, 0] = 2.0
        model.W_O[planted_layer, planted_head, 0, 2] = 2.0

        # Unembedding reads dim 2 exclusively for target vs foil logit difference
        model.W_U[2, tgt] = 2.0
        model.W_U[2, foil] = -2.0
        return model

    def forward(
        self,
        tokens: list[int] | np.ndarray,
        *,
        cache: ActivationCache | None = None,
        head_hook: HeadHook | None = None,
        resid_hook: ResidHook | None = None,
    ) -> np.ndarray:
        """Run a causal forward pass returning final-position logits of shape (seq, vocab)."""
        tok_arr = validate_token_sequence(tokens, self.vocab_size)
        seq_len = int(tok_arr.size)
        expected_shape = (seq_len, self.d_model)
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
                    hooked = np.asarray(head_hook(layer, head, head_out), dtype=float)
                    if hooked.shape != expected_shape or not np.all(np.isfinite(hooked)):
                        raise ValueError(
                            f"head_hook output for L{layer}H{head} must have shape "
                            f"{expected_shape} and finite values; got shape={hooked.shape}"
                        )
                    head_out = hooked
                if cache is not None:
                    cache.record(f"blocks.{layer}.attn.head_{head}.hook_out", head_out)
                layer_delta += head_out
            resid = resid + layer_delta
            if resid_hook is not None:
                hooked_resid = np.asarray(resid_hook(layer, resid), dtype=float)
                if hooked_resid.shape != expected_shape or not np.all(np.isfinite(hooked_resid)):
                    raise ValueError(
                        f"resid_hook output for L{layer} must have shape "
                        f"{expected_shape} and finite values; got shape={hooked_resid.shape}"
                    )
                resid = hooked_resid
            if cache is not None:
                cache.record(f"blocks.{layer}.hook_resid_post", resid)

        return resid @ self.W_U

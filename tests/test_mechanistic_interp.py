"""CPU unit tests for ARK's mechanistic interpretability workbench (`src/ark/interp/`)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from ark.experiments.registry import ExperimentRegistry
from ark.interp import (
    ActivationCache,
    TinyTransformer,
    compute_logit_lens,
    run_causal_activation_patching,
)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"vocab_size": 0}, "vocab_size must be a positive integer"),
        ({"d_model": 0}, "d_model must be a positive integer"),
        ({"n_layers": -1}, "n_layers must be a positive integer"),
        ({"n_heads": 0}, "n_heads must be a positive integer"),
        ({"n_heads": 3}, "d_model must be divisible by n_heads"),
        ({"d_model": True}, "d_model must be a positive integer"),
    ],
)
def test_transformer_rejects_invalid_dimensions(kwargs: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        TinyTransformer(**kwargs)


@pytest.mark.parametrize(
    "tokens",
    [
        [],
        [[1, 2]],
        [-1, 2],
        [1, 16],
        [1.5, 2.0],
        [True, False],
    ],
)
def test_forward_rejects_invalid_token_sequences(tokens: list) -> None:
    model = TinyTransformer()
    with pytest.raises(ValueError):
        model.forward(tokens)


def test_forward_accepts_integer_numpy_tokens() -> None:
    model = TinyTransformer()
    logits = model.forward(np.asarray([2, 0, 1], dtype=np.int64))
    assert logits.shape == (3, model.vocab_size)


def test_planted_head_rejects_invalid_indices_and_token_ids() -> None:
    with pytest.raises(ValueError, match="planted_layer"):
        TinyTransformer.with_planted_head(planted_layer=2)
    with pytest.raises(ValueError, match="planted_head"):
        TinyTransformer.with_planted_head(planted_head=2)
    with pytest.raises(ValueError, match="source_token"):
        TinyTransformer.with_planted_head(source_token=16)
    with pytest.raises(ValueError, match="different"):
        TinyTransformer.with_planted_head(source_token=2, corrupted_token=2)
    with pytest.raises(ValueError, match="different"):
        TinyTransformer.with_planted_head(target_token=5, foil_token=5)


def test_hooks_logit_lens_and_planted_head_causal_patching(tmp_path: Path) -> None:
    model = TinyTransformer.with_planted_head(
        planted_layer=1,
        planted_head=0,
        source_token=2,
        corrupted_token=3,
        target_token=5,
        foil_token=6,
    )
    clean_tokens = [2, 0, 1]
    corrupted_tokens = [3, 0, 1]

    cache = ActivationCache()
    logits = model.forward(clean_tokens, cache=cache)
    assert logits.shape == (3, 16)
    assert cache.get("blocks.1.attn.head_0.hook_out").shape == (3, 8)
    assert cache.get("blocks.1.hook_resid_post").shape == (3, 8)

    lens = compute_logit_lens(model, cache, target_token=5, foil_token=6)
    assert len(lens) == 3
    assert abs(lens[0]["logit_diff"]) < 1e-6
    assert abs(lens[1]["logit_diff"]) < 1e-6
    assert lens[2]["logit_diff"] > 1.0

    denoise = run_causal_activation_patching(
        model,
        clean_tokens=clean_tokens,
        corrupted_tokens=corrupted_tokens,
        target_token=5,
        foil_token=6,
        mode="denoising",
    )
    assert denoise["top_head"]["layer"] == 1
    assert denoise["top_head"]["head"] == 0
    assert denoise["top_head"]["normalized_effect"] >= 0.95
    for row in denoise["heads"]:
        if (row["layer"], row["head"]) != (1, 0):
            assert abs(row["normalized_effect"]) < 0.05

    noise = run_causal_activation_patching(
        model,
        clean_tokens=clean_tokens,
        corrupted_tokens=corrupted_tokens,
        target_token=5,
        foil_token=6,
        mode="noising",
    )
    assert noise["top_head"]["layer"] == 1
    assert noise["top_head"]["head"] == 0
    assert noise["top_head"]["normalized_effect"] >= 0.95
    # Noising must localize the same planted circuit without activating unrelated heads.
    for row in noise["heads"]:
        if (row["layer"], row["head"]) != (1, 0):
            assert abs(row["normalized_effect"]) < 0.05

    reg = ExperimentRegistry(tmp_path / "interp_reg")
    rec = reg.record_run(
        experiment_type="mechanistic_interp",
        target="tiny-2L-planted-L1H0",
        config={"mode": "denoising", "n_layers": 2, "n_heads": 2},
        metrics={"top_head_recovery": denoise["top_head"]["normalized_effect"]},
        artifact_payload=denoise,
        dataset_version="synthetic-planted-circuit-v1",
    )
    assert reg.verify_run(rec["run_id"])["verified"] is True
    assert len(reg.list_runs(experiment_type="mechanistic_interp")) == 1
    assert len(reg.list_runs(experiment_type="behavioral_eval")) == 0


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"corrupted_tokens": [3, 0]}, "same sequence length"),
        ({"clean_tokens": [2.0, 0.0, 1.0]}, "clean_tokens must contain integer"),
        ({"corrupted_tokens": [3, 0, 16]}, "corrupted_tokens contains token IDs"),
        ({"target_token": 16}, "target_token must be in"),
        ({"foil_token": -1}, "foil_token must be in"),
        ({"target_token": 5, "foil_token": 5}, "must be different"),
        ({"target_token": True}, "target_token must be an integer"),
        ({"mode": "random"}, "mode must be"),
    ],
)
def test_causal_patching_rejects_invalid_inputs(overrides: dict, message: str) -> None:
    model = TinyTransformer.with_planted_head()
    kwargs = {
        "clean_tokens": [2, 0, 1],
        "corrupted_tokens": [3, 0, 1],
        "target_token": 5,
        "foil_token": 6,
        "mode": "denoising",
    }
    kwargs.update(overrides)
    with pytest.raises(ValueError, match=message):
        run_causal_activation_patching(model, **kwargs)


def test_causal_patching_rejects_identical_clean_and_corrupted_runs() -> None:
    model = TinyTransformer.with_planted_head()
    with pytest.raises(ValueError, match="non-zero logit difference"):
        run_causal_activation_patching(
            model,
            clean_tokens=[2, 0, 1],
            corrupted_tokens=[2, 0, 1],
            target_token=5,
            foil_token=6,
        )

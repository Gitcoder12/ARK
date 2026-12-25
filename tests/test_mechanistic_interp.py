"""CPU unit tests for ARK's mechanistic interpretability workbench (`src/ark/interp/`)."""

from __future__ import annotations

from pathlib import Path

from ark.experiments.registry import ExperimentRegistry
from ark.interp import (
    ActivationCache,
    TinyTransformer,
    compute_logit_lens,
    run_causal_activation_patching,
)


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

    # Logit lens: signal appears only after layer 1 (where planted head lives)
    lens = compute_logit_lens(model, cache, target_token=5, foil_token=6)
    assert len(lens) == 3
    assert abs(lens[0]["logit_diff"]) < 1e-6
    assert abs(lens[1]["logit_diff"]) < 1e-6
    assert lens[2]["logit_diff"] > 1.0

    # Denoising causal patching: planted head recovers >= 95%, all dummy heads < 5%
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

    # Noising causal patching: corrupting planted head disrupts >= 95%, dummy heads < 5%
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

    # Record provenance cleanly under mechanistic_interp (strict separation from behavioral_eval)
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

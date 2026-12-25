"""Optional mechanistic interpretability workbench (`src/ark/interp/`).

Strictly separated from behavioral evaluation (`experiment_type="mechanistic_interp"`).
Base CPU CI runs on a transparent 2-layer synthetic NumPy transformer fixture with
planted causal heads; optional `[interp]` dependencies unlock `gpt2-small` / `pythia-70m`
scripts using `safetensors` only (never pickle).
"""

from ark.interp.hooks import ActivationCache
from ark.interp.logit_lens import compute_logit_lens
from ark.interp.patching import run_causal_activation_patching
from ark.interp.synthetic_transformer import TinyTransformer

__all__ = [
    "ActivationCache",
    "TinyTransformer",
    "compute_logit_lens",
    "run_causal_activation_patching",
]

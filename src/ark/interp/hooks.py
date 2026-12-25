"""Residual-stream and attention-head activation cache for mechanistic interpretability."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class ActivationCache:
    """Stores named transformer activations and shape provenance for causal inspection."""

    tensors: dict[str, np.ndarray] = field(default_factory=dict)

    def record(self, name: str, value: np.ndarray) -> None:
        self.tensors[name] = np.array(value, copy=True)

    def get(self, name: str) -> np.ndarray:
        if name not in self.tensors:
            raise KeyError(f"Activation {name!r} not found in cache")
        return self.tensors[name]

    def shapes(self) -> dict[str, tuple[int, ...]]:
        return {
            name: tuple(int(d) for d in arr.shape) for name, arr in sorted(self.tensors.items())
        }

    def summary(self) -> dict[str, Any]:
        return {
            "num_activations": len(self.tensors),
            "shapes": self.shapes(),
        }

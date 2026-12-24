"""Deterministic experiment manifests and fingerprints.

The manifest records inputs and provenance; it does not claim that a remote
model or nondeterministic hardware is itself reproducible.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class ExperimentManifest:
    name: str
    experiment_version: str
    model_id: str
    model_revision: str
    dataset_id: str
    dataset_revision: str
    code_revision: str
    seed: int
    parameters: Mapping[str, Any] = field(default_factory=dict)
    environment: Mapping[str, str] = field(default_factory=dict)
    schema_version: int = 1

    def validate(self) -> None:
        required = (
            "name", "experiment_version", "model_id", "model_revision",
            "dataset_id", "dataset_revision", "code_revision",
        )
        for key in required:
            if not str(getattr(self, key)).strip():
                raise ValueError(f"{key} is required")
        if self.seed < 0:
            raise ValueError("seed must be non-negative")
        if self.schema_version != 1:
            raise ValueError("unsupported manifest schema_version")
        _canonical(self.parameters)
        _canonical(self.environment)

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)

    def fingerprint(self) -> str:
        """SHA-256 over canonical JSON; mapping key order cannot change it."""
        payload = json.dumps(
            self.to_dict(), sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


def _canonical(value: Any) -> Any:
    """Validate JSON-compatible values and reject unstable/non-finite data."""
    try:
        encoded = json.dumps(value, sort_keys=True, allow_nan=False)
        return json.loads(encoded)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"manifest values must be finite JSON data: {exc}") from exc

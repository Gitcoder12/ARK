"""Offline contract tests for the real-model evaluation entry point."""

from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import patch

import pytest

from examples.run_real_model_evaluation import installed_model


def test_installed_model_records_exact_tag_and_digest():
    payload = {
        "models": [
            {
                "name": "qwen2.5:0.5b",
                "model": "qwen2.5:0.5b",
                "digest": "sha256:abc123",
                "size": 397821234,
                "details": {"family": "qwen2"},
            }
        ]
    }
    with patch(
        "examples.run_real_model_evaluation.urlopen",
        return_value=BytesIO(json.dumps(payload).encode("utf-8")),
    ):
        identity = installed_model("http://127.0.0.1:11434", "qwen2.5:0.5b")

    assert identity["installed_name"] == "qwen2.5:0.5b"
    assert identity["digest"] == "sha256:abc123"
    assert identity["size_bytes"] == 397821234


def test_installed_model_refuses_unavailable_model():
    with patch(
        "examples.run_real_model_evaluation.urlopen",
        return_value=BytesIO(b'{"models":[{"name":"other:latest"}]}'),
    ):
        with pytest.raises(RuntimeError, match="not installed"):
            installed_model("http://127.0.0.1:11434", "qwen2.5:0.5b")

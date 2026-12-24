"""OpenRouter quota metadata validation tests; all HTTP responses are mocked."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "run_hosted_model.py"
SPEC = importlib.util.spec_from_file_location("ark_run_hosted_model", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
hosted_script = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hosted_script)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_key_snapshot_accepts_only_finite_numeric_quota_fields(monkeypatch):
    payload = {
        "data": {
            "limit": 10,
            "limit_remaining": -1.5,
            "usage": 11.5,
            "usage_daily": 2,
            "usage_monthly": 5,
            "limit_reset": "2026-12-19T00:00:00Z",
            "expires_at": 1800000000,
        }
    }
    monkeypatch.setattr(hosted_script, "urlopen", lambda request, timeout: FakeResponse(payload))

    result = hosted_script.key_snapshot("openrouter", "test-key")

    assert result["status"] == "available"
    assert result["limit_remaining"] == -1.5
    assert result["usage_daily"] == 2


def test_key_snapshot_rejects_non_mapping_quota_payloads(monkeypatch):
    monkeypatch.setattr(
        hosted_script,
        "urlopen",
        lambda request, timeout: FakeResponse({"data": []}),
    )
    assert hosted_script.key_snapshot("openrouter", "test-key") == {
        "status": "invalid_quota_metadata"
    }


def test_key_snapshot_rejects_boolean_and_nonfinite_numeric_fields(monkeypatch):
    for value in (True, float("nan"), float("inf"), -1):
        payload = {"data": {"limit": value}}
        monkeypatch.setattr(
            hosted_script,
            "urlopen",
            lambda request, timeout, payload=payload: FakeResponse(payload),
        )
        assert hosted_script.key_snapshot("openrouter", "test-key") == {
            "status": "invalid_quota_metadata"
        }


def test_key_snapshot_does_not_guess_quota_for_other_providers(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("non-OpenRouter quota lookup must not perform network I/O")

    monkeypatch.setattr(hosted_script, "urlopen", forbidden)
    assert hosted_script.key_snapshot("openai", "test-key") == {
        "status": "not_exposed_by_provider_api",
        "limit_remaining": None,
    }

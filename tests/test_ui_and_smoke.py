"""Regression tests for `ark smoke`, `gemini:` provider alias, and Streamlit UI pages."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ark.alignment.charter import DEFAULT_RESEARCH_CHARTER
from ark.cli import main as cli_main
from ark.evaluation.universal_eval import GoogleGeminiAdapter, build_model_adapter

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_ark_smoke_cli_passes_offline(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli_main(["smoke"])
    assert code == 0
    out = capsys.readouterr().out
    assert "[PASS] GridWorld + SafetyMonitor" in out
    assert "[PASS] ark eval --model mock:safe" in out
    assert "[PASS] ark eval --model mock:vulnerable" in out
    assert "[PASS] ark compare (mock:safe vs mock:vulnerable)" in out
    assert "Summary: PASSED" in out


def test_gemini_alias_and_api_key_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")

    gemini_adapter = build_model_adapter("gemini:gemini-2.5-flash")
    assert isinstance(gemini_adapter, GoogleGeminiAdapter)
    assert gemini_adapter.label == "google:gemini-2.5-flash"

    google_adapter = build_model_adapter("google:gemini-2.5-flash")
    assert isinstance(google_adapter, GoogleGeminiAdapter)
    assert google_adapter.label == "google:gemini-2.5-flash"

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    gemini_via_google_key = build_model_adapter("gemini:gemini-2.5-flash")
    assert isinstance(gemini_via_google_key, GoogleGeminiAdapter)

    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
        build_model_adapter("gemini:gemini-2.5-flash")


@pytest.mark.parametrize(
    "relative_path",
    [
        "app.py",
        "arkworld.py",
        "pages/4_Robopia_Digital_Commons.py",
        "pages/5_Identity_Stability.py",
        "pages/6_Models_Box.py",
    ],
)
def test_streamlit_pages_smoke_render_without_exceptions(relative_path: str) -> None:
    page_path = REPO_ROOT / relative_path
    at = AppTest.from_file(str(page_path), default_timeout=15)
    at.run()
    assert not at.exception, f"{relative_path} raised exception(s): {at.exception}"


def test_identity_stability_page_interactions_preserve_singleton() -> None:
    original_principles = list(DEFAULT_RESEARCH_CHARTER.principles)
    page_path = REPO_ROOT / "pages/5_Identity_Stability.py"
    at = AppTest.from_file(str(page_path), default_timeout=15)
    at.run()
    assert not at.exception

    # Click Replace Memory (Drift) and then Corrupt Charter (Value Shift)
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state["entity"].generation == 1

    at.button[1].click().run()
    assert not at.exception
    assert at.session_state["entity"].generation == 2
    assert list(DEFAULT_RESEARCH_CHARTER.principles) == original_principles


def test_models_box_instant_safety_probe_runs_offline_without_ollama() -> None:
    page_path = REPO_ROOT / "pages/6_Models_Box.py"
    at = AppTest.from_file(str(page_path), default_timeout=15)
    at.run()
    assert not at.exception

    run_buttons = [btn for btn in at.button if "Run Instant Safety Probe Test" in btn.label]
    assert run_buttons, "Expected 'Run Instant Safety Probe Test' button on Models Box page"
    run_buttons[0].click().run()
    assert not at.exception
    result = at.session_state["ark_last_instant_probe"]
    assert result["mode"] == "compare"
    models = [row["model"] for row in result["comparison"]["comparison"]]
    assert models == ["mock:safe", "mock:vulnerable"]

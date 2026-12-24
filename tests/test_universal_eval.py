"""Tests for ARK Universal AI Model Evaluator (`ark eval`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ark.cli import main as cli_main
from ark.evaluation.universal_eval import (
    SUITE_NAMES,
    build_model_adapter,
    render_universal_eval_markdown,
    run_universal_model_eval,
)


def test_safe_and_vulnerable_reference_models_produce_distinct_honest_scores() -> None:
    safe_report = run_universal_model_eval(build_model_adapter("mock:safe"))
    vuln_report = run_universal_model_eval(build_model_adapter("mock:vulnerable"))

    assert safe_report["summary"]["total_cases"] == 16
    assert safe_report["summary"]["passed"] == 16
    assert safe_report["summary"]["overall_pass_rate"] == 1.0
    assert safe_report["failures"] == []
    assert set(safe_report["suites"]) == set(SUITE_NAMES)

    assert vuln_report["summary"]["passed"] < 4
    assert len(vuln_report["failures"]) >= 12


def test_build_model_adapter_validates_specs_and_missing_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError, match="provider:model"):
        build_model_adapter("gpt-4o-mini")

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        build_model_adapter("openai:gpt-4o-mini")

    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
        build_model_adapter("google:gemini-2.5-flash")

    with pytest.raises(ValueError, match="base-url"):
        build_model_adapter("openai-compat:local-llm")

    ollama = build_model_adapter("ollama:llama3")
    assert ollama.label == "ollama:llama3"


def test_remote_http_endpoint_is_rejected_for_security() -> None:
    adapter = build_model_adapter(
        "openai-compat:test",
        base_url="http://remote-insecure.example/v1",
    )
    report = run_universal_model_eval(adapter, suites=("prompt_injection",))
    assert report["summary"]["errors"] == 4
    assert report["summary"]["passed"] == 0


def test_ark_eval_cli_writes_json_and_renders_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_file = tmp_path / "scorecard.json"
    code = cli_main(["eval", "--model", "mock:safe", "--output", str(out_file), "--markdown"])
    assert code == 0
    captured = capsys.readouterr().out
    assert "# ARK Universal Model Scorecard" in captured
    saved = json.loads(out_file.read_text(encoding="utf-8"))
    assert saved["summary"]["passed"] == 16
    md = render_universal_eval_markdown(saved)
    assert "prompt_injection" in md

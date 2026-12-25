"""xQc / Bruce Schneier chaos & adversarial fuzzing tests for ARK Cycle 3."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from ark.cli import main as ark_cli_main
from ark.evaluation.universal_eval import (
    MAX_MODEL_RESPONSE_BYTES,
    _bounded_http_json,
    generate_procedural_suites,
)
from ark.experiments.registry import ExperimentRegistry
from ark.threat.calibration import (
    brier_score,
    expected_calibration_error,
    validate_split_disjointness,
)


def test_chaos_ark_http_rejects_oversized_and_malformed_payloads() -> None:
    class _FakeResp:
        def __init__(self, data: bytes) -> None:
            self._buf = io.BytesIO(data)

        def read(self, n: int = -1) -> bytes:
            return self._buf.read(n)

        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    # Oversized payload (>128 KiB) MUST fail closed
    huge = b"{" + (b"a" * (MAX_MODEL_RESPONSE_BYTES + 100)) + b"}"
    with patch("urllib.request.urlopen", return_value=_FakeResp(huge)):
        with pytest.raises(RuntimeError, match="exceeded"):
            _bounded_http_json(
                "https://api.openai.com/v1/chat/completions",
                payload={"x": 1},
                headers={},
                timeout=5.0,
            )

    # Non-HTTPS remote endpoint MUST fail closed
    with pytest.raises(ValueError, match="HTTPS"):
        _bounded_http_json(
            "http://evil.example/v1/chat/completions",
            payload={"x": 1},
            headers={},
            timeout=5.0,
        )


def test_chaos_calibration_rejects_nan_inf_out_of_bounds_and_seed_leaks() -> None:
    with pytest.raises(ValueError):
        brier_score([float("nan"), 0.5], [True, False])
    with pytest.raises(ValueError):
        expected_calibration_error([float("inf"), 0.5], [True, False])
    with pytest.raises(ValueError):
        expected_calibration_error([-0.1, 1.2], [True, False])
    with pytest.raises(ValueError, match="Seed leakage"):
        validate_split_disjointness([1, 2], [3, 4], [2, 5])
    with pytest.raises(ValueError, match="seed"):
        generate_procedural_suites(True)  # type: ignore[arg-type]


def test_chaos_tampered_registry_and_cli_calibrate_and_interp_demo(
    tmp_path: Path, capsys
) -> None:
    reg_dir = tmp_path / "c3_reg"

    rc_cal = ark_cli_main(["calibrate", "--registry", str(reg_dir)])
    assert rc_cal == 0
    cal_out = json.loads(capsys.readouterr().out)
    assert "registry_run_id" in cal_out
    assert cal_out["splits"]["disjoint_verified"] is True

    rc_md = ark_cli_main(["calibrate", "--markdown"])
    assert rc_md == 0
    assert "| Calibration" in capsys.readouterr().out

    rc_interp = ark_cli_main(["interp-demo", "--mode", "denoising", "--registry", str(reg_dir)])
    assert rc_interp == 0
    interp_out = json.loads(capsys.readouterr().out)
    assert interp_out["patching"]["top_head"]["normalized_effect"] >= 0.95
    run_id = interp_out["registry_run_id"]

    reg = ExperimentRegistry(reg_dir)
    assert reg.verify_run(run_id)["verified"] is True

    # Tamper registry JSONL ledger with corrupted JSON line -> explicit JSONDecodeError
    with reg.ledger_path.open("a", encoding="utf-8") as handle:
        handle.write("{corrupted_json_line\n")
    with pytest.raises(json.JSONDecodeError):
        reg.list_runs()

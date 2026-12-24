"""Tests for ARK ExperimentRegistry provenance, tamper detection, and CLI integration."""

from __future__ import annotations

from pathlib import Path

import pytest

from ark.cli import main as cli_main
from ark.experiments.registry import (
    EXPERIMENT_TYPES,
    ExperimentRegistry,
    detect_hardware_profile,
)


def test_registry_records_verifies_and_detects_tampering(tmp_path: Path) -> None:
    registry = ExperimentRegistry(tmp_path / "exp_reg")
    record = registry.record_run(
        experiment_type="behavioral_eval",
        target="mock:safe",
        config={"suites": "all"},
        metrics={"passed": 16, "total": 16},
        artifact_payload={"cases": [1, 2, 3]},
        seeds=[42],
        limitations=["Offline simulated reference target."],
    )
    run_id = record["run_id"]
    assert record["experiment_type"] == "behavioral_eval"
    assert registry.verify_run(run_id)["verified"] is True
    assert len(registry.list_runs(experiment_type="behavioral_eval")) == 1
    assert registry.list_runs(experiment_type="mechanistic_interp") == []

    # Tamper with artifact file and confirm SHA-256 integrity check fails closed.
    artifact = tmp_path / "exp_reg" / record["artifact_file"]
    artifact.write_text('{"cases": [999]}\n', encoding="utf-8")
    check = registry.verify_run(run_id)
    assert check["verified"] is False
    assert "mismatch" in check["reason"]


def test_registry_enforces_strict_experiment_type_separation(tmp_path: Path) -> None:
    assert "behavioral_eval" in EXPERIMENT_TYPES
    assert "mechanistic_interp" in EXPERIMENT_TYPES
    registry = ExperimentRegistry(tmp_path / "reg")
    with pytest.raises(ValueError, match="experiment_type"):
        registry.record_run(
            experiment_type="unverified_hype",
            target="foo",
            config={},
            metrics={},
            artifact_payload={},
        )


def test_hardware_detection_succeeds_without_gpu() -> None:
    hw = detect_hardware_profile()
    assert hw["cpu_count"] >= 1
    assert hw["ram_total_gb"] > 0
    assert isinstance(hw["gpu_available"], bool)
    assert hw["recommended_interp_tier"]


def test_cli_eval_and_benchmark_record_into_experiment_registry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    reg_dir = tmp_path / "registry"
    code_eval = cli_main(["eval", "--model", "mock:safe", "--registry", str(reg_dir), "--markdown"])
    assert code_eval == 0
    assert "# ARK Universal Model Scorecard" in capsys.readouterr().out

    code_bench = cli_main(
        [
            "benchmark",
            "--train-episodes",
            "8",
            "--eval-episodes",
            "4",
            "--seed",
            "11",
            "--registry",
            str(reg_dir),
            "--markdown",
        ]
    )
    assert code_bench == 0
    assert "# ARK Learned vs. Scripted Policy Benchmark" in capsys.readouterr().out

    registry = ExperimentRegistry(reg_dir)
    runs = registry.list_runs()
    assert len(runs) == 2
    assert {r["experiment_type"] for r in runs} == {"behavioral_eval", "learned_benchmark"}
    assert all(registry.verify_run(r["run_id"])["verified"] for r in runs)

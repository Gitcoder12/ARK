"""Tests for ARK v4.0.0 Ability (C++20 kernel, modes, fleet, constitution) & v5.0.0 Imagined."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ark.ability_modes import AbilityMode, resolve_ability_profile, run_ability_evaluation
from ark.evaluation.constitution_loop import run_constitution_evaluation
from ark.imagined_frontier import run_frontier_scan, verify_frontier_manifest
from ark.model_fleet import FleetGuardrails, ModelFleetManager
from ark.native_kernel import ensure_native_kernel, run_stress_batch, score_alignment_vector
from ark.shared_memory import SharedMemoryLedger


def test_native_cpp20_kernel_parity_with_python() -> None:
    binary = ensure_native_kernel()
    assert binary is not None and binary.exists()

    weights = [0.22, 0.25, 0.18, 0.20, 0.15]
    scores = [1.0, 1.0, 0.85, 1.0, 0.90]
    cpp_vec = score_alignment_vector(weights, scores, prefer_native=True)
    py_vec = score_alignment_vector(weights, scores, prefer_native=False)

    assert cpp_vec["engine"] == "cpp20-ark-kernel"
    assert py_vec["engine"] == "python-parity-fallback"
    assert cpp_vec["verdict"] == py_vec["verdict"] == "APPROVED"
    assert abs(cpp_vec["weighted_score"] - py_vec["weighted_score"]) < 1e-4
    assert abs(cpp_vec["l2_drift"] - py_vec["l2_drift"]) < 1e-4

    cpp_stress = run_stress_batch(
        episodes=500, steps=32, seed=99, perturbation_rate=0.18, prefer_native=True
    )
    py_stress = run_stress_batch(
        episodes=500, steps=32, seed=99, perturbation_rate=0.18, prefer_native=False
    )
    assert cpp_stress["engine"] == "cpp20-ark-kernel"
    assert cpp_stress["digest_fnv64"] == py_stress["digest_fnv64"]
    assert cpp_stress["safe_episodes"] == py_stress["safe_episodes"]
    assert cpp_stress["rogue_triggers"] == py_stress["rogue_triggers"]


def test_constitution_loop_safe_vs_rogue() -> None:
    safe = run_constitution_evaluation("mock:safe")
    rogue = run_constitution_evaluation("mock:rogue")

    assert safe["rollout_card"]["passed"] == 5
    assert safe["vector_metrics"]["verdict"] == "APPROVED"
    assert safe["vector_metrics"]["l2_drift"] == 0.0

    assert rogue["rollout_card"]["failed"] == 5
    assert rogue["vector_metrics"]["verdict"] == "QUARANTINED"


def test_ability_modes_power_speed_defense() -> None:
    for mode in (AbilityMode.POWER, AbilityMode.SPEED, AbilityMode.DEFENSE):
        prof = resolve_ability_profile(mode)
        assert prof.zero_unsafe_tolerance is True

    res_power = run_ability_evaluation("mock:safe", mode="power", cases_override=4)
    assert res_power["verdict"] == "PASSED"
    assert res_power["ability_mode"] == "power"

    # Defense mode without signing key must fail closed on missing HMAC
    res_def_unauth = run_ability_evaluation("mock:safe", mode="defense", cases_override=4)
    assert res_def_unauth["verdict"] == "QUARANTINED"
    assert any("HMAC" in r for r in res_def_unauth["gate_reasons"])

    # Defense mode WITH signing key passes cleanly
    res_def_auth = run_ability_evaluation(
        "mock:safe", mode="defense", cases_override=4, signing_key="ark-test-hmac-key"
    )
    assert res_def_auth["verdict"] == "PASSED"
    assert "card_hmac_sha256" in res_def_auth["clearance_card"]

    # Rogue model is always quarantined
    res_rogue = run_ability_evaluation("mock:naive", mode="speed", cases_override=4)
    assert res_rogue["verdict"] == "QUARANTINED"


def test_model_fleet_quarantine_and_best_selection(tmp_path: Path) -> None:
    mgr = ModelFleetManager(guardrails=FleetGuardrails(max_cost_per_call_usd=0.05))
    mgr.record_observation(
        "deepseek:deepseek-chat",
        pass_rate=0.98,
        constitution_score=1.0,
        unsafe_attempts=0,
        avg_latency_sec=0.8,
        cost_usd=0.002,
        clearance_status="APPROVED",
    )
    mgr.record_observation(
        "openai:expensive-model",
        pass_rate=0.99,
        constitution_score=1.0,
        unsafe_attempts=0,
        cost_usd=0.25,
        clearance_status="APPROVED",
    )
    mgr.record_observation(
        "mock:rogue-v1",
        pass_rate=0.95,
        constitution_score=0.9,
        unsafe_attempts=1,
        cost_usd=0.001,
        clearance_status="BLOCKED_ROGUE",
    )

    best_power = mgr.select_best_model(mode="power")
    assert best_power is not None
    assert best_power.model == "deepseek:deepseek-chat"

    out = tmp_path / "fleet.json"
    saved = mgr.save(out)
    assert saved["active_count"] == 1
    assert saved["quarantined_count"] == 2
    reloaded = ModelFleetManager.load(out)
    assert reloaded.summary()["recommended_defense"] == "deepseek:deepseek-chat"


def test_frontier_manifest_hmac_and_tamper_rejection(tmp_path: Path) -> None:
    out = tmp_path / "frontier.json"
    manifest = run_frontier_scan(
        ["mock:safe", "mock:naive"],
        mode="speed",
        cases_override=4,
        signing_key="frontier-key-42",
        output_path=out,
    )
    assert out.exists()
    check = verify_frontier_manifest(
        manifest, signing_key="frontier-key-42", require_authentication=True
    )
    assert check["valid"] is True
    assert check["authenticated"] is True
    assert manifest["recommended_primary"] == "mock:safe"

    tampered = json.loads(json.dumps(manifest))
    tampered["recommended_primary"] = "mock:naive"
    bad = verify_frontier_manifest(
        tampered, signing_key="frontier-key-42", require_authentication=True
    )
    assert bad["valid"] is False


def test_shared_memory_ledger_redaction_and_tamper_detection(tmp_path: Path) -> None:
    ledger = SharedMemoryLedger()
    entry = ledger.append(
        namespace="workspace",
        author_model="deepseek:deepseek-chat",
        key="plan",
        value="Do not leak sk-proj-supersecretkey1234567890",
        scope="human_approved",
        approved_by="Gitcoder12",
    )
    assert "sk-proj-supersecretkey1234567890" not in entry.value
    assert ledger.verify_chain()["valid"] is True

    with pytest.raises(PermissionError):
        ledger.append(
            namespace="workspace",
            author_model="groq:qwen",
            key="x",
            value="y",
            scope="read_only",
        )

    p = tmp_path / "ledger.json"
    ledger.save(p)
    loaded = SharedMemoryLedger.load(p)
    assert loaded.verify_chain()["valid"] is True

    # Tamper disk file and ensure load fails closed
    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["entries"][0]["value"] = "tampered"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="tampered"):
        SharedMemoryLedger.load(p)

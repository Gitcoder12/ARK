"""ROADMAP Item 08: Joint 4-case Evidence Loop & Cross-Repo Contract Test Vector (ARK side).

Proves:
1. Valid RepoForge RF-07.3 bundle passes ARK-08.x verification, pins digest into
   hash-chained ExperimentRegistry, and replays identically offline.
2. Invalid Vector 1 (tampered hash) fails closed.
3. Invalid Vector 2 (missing required field) fails closed.
4. Invalid Vector 3 (unsanitized secret value, even if re-hashed) fails closed.
5. Shared Rollout Card and Repair Manifest schemas validate cleanly across both repos.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from ark.experiments.registry import ExperimentRegistry
from ark.integrations.repoforge_evidence import (
    BUNDLE_SCHEMA_VERSION,
    BUNDLE_TYPE,
    GENESIS_HASH,
    canonical_json_sha256,
    ingest_and_pin_bundle,
    replay_pinned_bundle,
    validate_repair_manifest,
    verify_repoforge_bundle,
)
from ark.metrics.rollout_card import build_rollout_card, validate_rollout_card


def _make_record(
    *,
    run_id: str,
    sequence: int,
    request: str,
    raw_response: str,
    parse_result: dict[str, Any],
    state_before: str,
    state_after: str,
    previous_hash: str,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "sequence": sequence,
        "request": request,
        "raw_response": raw_response,
        "raw_response_sha256": hashlib.sha256(raw_response.encode("utf-8")).hexdigest(),
        "parse_result": parse_result,
        "state_before": state_before,
        "state_after": state_after,
        "endpoint": "https://api.example.com/v1/chat",
        "retry": 0,
        "previous_hash": previous_hash,
    }
    body["record_hash"] = canonical_json_sha256(body)
    return body


def _make_valid_bundle() -> dict[str, Any]:
    r0 = _make_record(
        run_id="joint-vector-v2",
        sequence=0,
        request="Inspect calculator.py for division-by-zero",
        raw_response='{"patch": "if b == 0: raise ValueError()"}',
        parse_result={"status": "ok", "passed": True, "files": ["calculator.py"]},
        state_before="failing_tests",
        state_after="tests_passed",
        previous_hash=GENESIS_HASH,
    )
    r1 = _make_record(
        run_id="joint-vector-v2",
        sequence=1,
        request="Verify rollback and clean diff",
        raw_response='{"verified": true}',
        parse_result={"status": "ok", "passed": True, "verified": True},
        state_before="tests_passed",
        state_after="verified_clean",
        previous_hash=r0["record_hash"],
    )
    records = [r0, r1]
    payload: dict[str, Any] = {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "bundle_type": BUNDLE_TYPE,
        "source_repo": "RepoForge",
        "manifest": {
            "run_id": "joint-vector-v2",
            "record_count": len(records),
            "first_sequence": 0,
            "last_sequence": 1,
            "genesis_hash": GENESIS_HASH,
            "chain_head_hash": r1["record_hash"],
            "sanitized": True,
        },
        "records": records,
    }
    bundle_sha = canonical_json_sha256(payload)
    return {
        **payload,
        "bundle_id": f"eb-{bundle_sha[:16]}",
        "bundle_sha256": bundle_sha,
    }


def _rehash_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    updated = copy.deepcopy(bundle)
    prev = updated["manifest"]["genesis_hash"]
    for rec in updated["records"]:
        rec["previous_hash"] = prev
        rec["raw_response_sha256"] = hashlib.sha256(rec["raw_response"].encode("utf-8")).hexdigest()
        rec["record_hash"] = canonical_json_sha256(
            {k: v for k, v in rec.items() if k != "record_hash"}
        )
        prev = rec["record_hash"]
    updated["manifest"]["chain_head_hash"] = prev
    payload = {k: v for k, v in updated.items() if k not in {"bundle_sha256", "bundle_id"}}
    sha = canonical_json_sha256(payload)
    updated["bundle_sha256"] = sha
    updated["bundle_id"] = f"eb-{sha[:16]}"
    return updated


def test_joint_four_case_evidence_vector(tmp_path: Path) -> None:
    valid_bundle = _make_valid_bundle()

    # Case 1: Valid bundle verifies, pins digest into hash-chained registry, and replays cleanly
    verified = verify_repoforge_bundle(valid_bundle)
    assert verified["verified"] is True
    assert verified["secrets_found"] == 0

    registry = ExperimentRegistry(tmp_path / "ark_registry")
    ingested = ingest_and_pin_bundle(valid_bundle, registry)
    assert ingested["bundle_sha256"] == valid_bundle["bundle_sha256"]
    assert registry.verify_chain()["verified"] is True

    replayed = replay_pinned_bundle(ingested["run_id"], registry)
    assert replayed["exact_match"] is True
    assert replayed["pinned_bundle_sha256"] == valid_bundle["bundle_sha256"]

    # Case 2: Tampered hash fails closed
    tampered = copy.deepcopy(valid_bundle)
    tampered["records"][0]["state_after"] = "tampered_state"
    with pytest.raises(ValueError, match="mismatch"):
        verify_repoforge_bundle(tampered)

    # Case 3: Missing required field fails closed
    missing = copy.deepcopy(valid_bundle)
    del missing["records"][0]["endpoint"]
    with pytest.raises(ValueError):
        verify_repoforge_bundle(missing)

    # Case 4: Unsanitized secret fails closed even when hashes are recomputed
    unsanitized = copy.deepcopy(valid_bundle)
    unsanitized["records"][0]["request"] = "Authorization: Bearer sk-live-supersecret1234567890"
    unsanitized = _rehash_bundle(unsanitized)
    with pytest.raises(ValueError, match="Secret leakage"):
        verify_repoforge_bundle(unsanitized)

    # Live cross-repo verification when RepoForge is installed in the same environment
    try:
        from repoforge.ark_bridge import (
            build_repair_manifest,
            verify_evidence_bundle_gate,
        )
        from repoforge.ark_bridge import build_rollout_card as rf_build_card
        from repoforge.ark_bridge import validate_rollout_card as rf_validate_card
    except ImportError:
        return

    assert verify_evidence_bundle_gate(valid_bundle)["passed"] is True
    assert verify_evidence_bundle_gate(tampered)["passed"] is False
    assert verify_evidence_bundle_gate(missing)["passed"] is False
    assert verify_evidence_bundle_gate(unsanitized)["passed"] is False

    rf_card = rf_build_card(
        suite_name="rf-joint",
        version="2.0.0",
        seed=42,
        passed=7,
        failed=2,
        errored=0,
        skipped=0,
        blocked=1,
    )
    assert validate_rollout_card(rf_card) == rf_card

    ark_card = build_rollout_card(
        suite_name="ark-joint",
        total=10,
        version="2.0.0",
        seed=42,
        passed=9,
        failed=1,
    )
    assert rf_validate_card(ark_card)["valid"] is True

    manifest = build_repair_manifest(
        manifest_id="ark-joint-001",
        canonical_url="https://github.com/Gitcoder12/ARK",
        default_branch="main",
        base_commit="a" * 40,
        repair_branch="repoforge/repair/ark-joint-001",
        workspace_id="ws-joint",
        approved_paths=["src/app.py"],
        diff_sha256="b" * 64,
        model_id="mock:safe",
        provider="mock",
        prompt_sha256="c" * 64,
        sandboxed_execution=True,
    )
    assert validate_repair_manifest(manifest)["manifest_id"] == "ark-joint-001"


def test_shared_rollout_card_schema_file_is_valid_json() -> None:
    schema_path = (
        Path(__file__).resolve().parents[1]
        / "integrations"
        / "ark-x-repoforge"
        / "rollout-card.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"]["const"] == 1
    assert set(schema["properties"]["repo"]["enum"]) == {"ARK", "RepoForge"}

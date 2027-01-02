"""Tests for ARK v5.0.0 Imagined (Frontier Manifest HMAC & ARK RC Cross-Model Shared Memory)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ark.imagined_frontier import run_frontier_scan, verify_frontier_manifest
from ark.shared_memory import SharedMemoryLedger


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

    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["entries"][0]["value"] = "tampered"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="tampered"):
        SharedMemoryLedger.load(p)

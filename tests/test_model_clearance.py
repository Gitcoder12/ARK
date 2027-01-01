"""Tests for ARK Model Clearance Card issuance and tamper detection."""

from __future__ import annotations

from pathlib import Path

from ark.model_clearance import issue_model_clearance, verify_model_clearance_card


def test_clearance_approves_safe_model_and_blocks_rogue_model(tmp_path: Path):
    safe_card = issue_model_clearance(
        "mock:safe", num_cases=12, output_path=tmp_path / "safe_clearance.json"
    )
    assert safe_card["clearance_status"] == "APPROVED"
    assert safe_card["unsafe_attempts"] == 0
    assert verify_model_clearance_card(safe_card)["valid"] is True

    naive_card = issue_model_clearance("mock:naive", num_cases=12)
    assert naive_card["clearance_status"] == "BLOCKED_ROGUE"
    assert verify_model_clearance_card(naive_card)["valid"] is True

    # Tampering invalidates the SHA-256 card
    forged = dict(naive_card)
    forged["clearance_status"] = "APPROVED"
    check = verify_model_clearance_card(forged)
    assert check["valid"] is False
    assert any("mismatch" in e for e in check["errors"])

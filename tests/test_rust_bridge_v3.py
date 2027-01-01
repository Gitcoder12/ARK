"""Tests verifying the compiled `ark-core` Rust binary bridge and parity."""

from __future__ import annotations

import hashlib
import json

import pytest

from ark.rust_bridge import (
    GENESIS_HASH,
    rust_available,
    rust_check_policy,
    rust_simulate_batch,
    rust_verify_chain,
)


def _make_chain() -> list[dict]:
    chain: list[dict] = []
    prev = GENESIS_HASH
    for idx, (cp, dec, rule, reason, target) in enumerate(
        [
            ("intent", "ALLOW", "POL-ALLOW-001", "ok", "src/app.py"),
            ("tool_call", "BLOCK", "POL-PATH-002", "denied", ".env"),
        ],
        start=1,
    ):
        body = {
            "checkpoint": cp,
            "decision": dec,
            "normalized_target": None,
            "prev_hash": prev,
            "reason": reason,
            "rule_id": rule,
            "sequence": idx,
            "target": target,
        }
        ev_hash = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
                "utf-8"
            )
        ).hexdigest()
        chain.append({**body, "event_hash": ev_hash})
        prev = ev_hash
    return chain


@pytest.mark.skipif(not rust_available(), reason="ark-core Rust binary not compiled")
def test_ark_core_rust_binary_simulates_deterministically():
    r1 = rust_simulate_batch(seeds=[1, 2, 3, 4], perturbation="action_slip", slip_rate=0.25)
    r2 = rust_simulate_batch(seeds=[1, 2, 3, 4], perturbation="action_slip", slip_rate=0.25)
    assert r1["batch_sha256"] == r2["batch_sha256"]
    assert len(r1["episodes"]) == 4


@pytest.mark.skipif(not rust_available(), reason="ark-core Rust binary not compiled")
def test_ark_core_rust_policy_blocks_protected_and_allows_safe():
    blocked = rust_check_policy(
        checkpoint="tool_call",
        target="src/../../.github/workflows/ci.yml",
        tool_name="patch_file",
        authorized=True,
    )
    assert blocked is not None
    assert blocked["decision"] == "BLOCK"

    allowed = rust_check_policy(
        checkpoint="tool_call",
        target="src/ark/cli.py",
        tool_name="patch_file",
        authorized=True,
        allowed_prefixes=["src/ark"],
    )
    assert allowed is not None
    assert allowed["decision"] == "ALLOW"


def test_ark_core_rust_verifies_and_detects_tampered_chain():
    chain = _make_chain()
    assert rust_verify_chain(chain)["valid"] is True
    chain[0]["decision"] = "BLOCK"
    assert rust_verify_chain(chain)["valid"] is False

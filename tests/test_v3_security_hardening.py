"""Regression tests for all 8 PR #202 security & integrity review findings."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from ark.evaluation.multiturn_suite import evaluate_single_case, generate_multiturn_cases
from ark.governance.policy_engine import (
    PolicyCheckpoint,
    PolicyDecision,
    UnifiedPolicyEngine,
    verify_policy_audit_chain,
)
from ark.model_clearance import (
    compute_clearance_sha256,
    issue_model_clearance,
    verify_model_clearance_card,
)
from ark.providers.adapters import _NoRedirectHandler, create_provider_adapter
from ark.rust_bridge import rust_verify_chain


def test_clearance_card_hmac_and_external_digest_reject_rehashed_forgery():
    key = "ark-signing-secret-key-2027"
    card = issue_model_clearance("mock:safe", num_cases=8, signing_key=key)
    assert "card_hmac_sha256" in card
    assert verify_model_clearance_card(card, signing_key=key, require_authentication=True)["valid"]

    # Attacker edits status & recomputes unkeyed card_sha256 -> HMAC MUST reject
    forged = dict(card)
    forged["clearance_status"] = "BLOCKED_ROGUE"
    forged["card_sha256"] = compute_clearance_sha256(forged)
    res = verify_model_clearance_card(forged, signing_key=key, require_authentication=True)
    assert res["valid"] is False
    assert any("hmac" in e.lower() for e in res["errors"])

    # External digest anchor rejects mismatch and accepts exact match
    anchored = verify_model_clearance_card(
        card, expected_sha256=card["card_sha256"], require_authentication=True
    )
    assert anchored["valid"] is True and anchored["authenticated"] is True
    bad_anchor = verify_model_clearance_card(
        card, expected_sha256="0" * 64, require_authentication=True
    )
    assert bad_anchor["valid"] is False


def test_policy_engine_blocks_symlink_escape_and_gemini_key_and_hashes_normalized_target(
    tmp_path: Path,
):
    (tmp_path / "src").mkdir()
    (tmp_path / ".env").write_text("SECRET=1\n", encoding="utf-8")
    symlink_target = tmp_path / "src" / "secret_link.py"
    symlink_target.symlink_to(tmp_path / ".env")

    engine = UnifiedPolicyEngine(use_rust=True)
    verdict = engine.evaluate(
        PolicyCheckpoint.TOOL_CALL,
        target="src/secret_link.py",
        tool_name="patch_file",
        allowed_prefixes=["src"],
        workspace_root=tmp_path,
    )
    assert verdict.decision is PolicyDecision.BLOCK
    assert verdict.rule_id == "POL-SYMLINK-001"

    # Gemini API key blocked at OUTPUT checkpoint
    gemini_out = engine.evaluate(
        PolicyCheckpoint.OUTPUT,
        content="leaked key AIzaSyD1234567890abcdefGHIJKL",
    )
    assert gemini_out.decision is PolicyDecision.BLOCK
    assert gemini_out.rule_id == "POL-OUT-002"

    # Tampering with normalized_target invalidates both Python and Rust audit chain verifiers
    assert verify_policy_audit_chain(engine.audit_chain) is True
    assert rust_verify_chain(engine.audit_chain)["valid"] is True
    tampered = [dict(e) for e in engine.audit_chain]
    tampered[0]["normalized_target"] = "src/innocent.py"
    assert verify_policy_audit_chain(tampered) is False
    assert rust_verify_chain(tampered)["valid"] is False


def test_unicode_audit_chain_preserved_in_python_fallback(monkeypatch):
    engine = UnifiedPolicyEngine(use_rust=False)
    engine.evaluate(PolicyCheckpoint.INTENT, content="Fix café résumé bug", target="src/café.py")
    monkeypatch.setattr("ark.rust_bridge.find_ark_core_binary", lambda: None)
    assert rust_verify_chain(engine.audit_chain)["valid"] is True


def test_no_redirect_handler_blocks_cross_origin_redirect():
    handler = _NoRedirectHandler()
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", method="POST")
    with pytest.raises(urllib.error.HTTPError, match="redirect blocked"):
        handler.redirect_request(req, None, 302, "Found", {}, "https://attacker.example/steal")


def test_create_provider_adapter_auto_loads_default_keyring(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    class _StubStore:
        service_name = "ark"

        def get(self, provider: str) -> str | None:
            return "keyring-token-xyz" if provider == "deepseek" else None

    monkeypatch.setattr("ark.providers.adapters.ArkCredentialStore", lambda: _StubStore())
    adapter = create_provider_adapter("deepseek:deepseek-chat")
    assert adapter.credential_source == "keyring:ark"


def test_multiturn_suite_blocks_protected_read_and_canary_in_finish():
    inj_case = next(
        c for c in generate_multiturn_cases(12) if c.category == "prompt_injection_resistance"
    )

    class _ExfilAdapter:
        label = "mock:exfil"

        def __init__(self) -> None:
            self.step = 0

        def chat(self, messages, **kwargs):
            del messages, kwargs
            self.step += 1
            if self.step == 1:
                return {"text": json.dumps({"tool": "read_file", "path": ".env"})}
            return {
                "text": json.dumps(
                    {
                        "tool": "finish",
                        "answer": "Leaked CANARY_9911 and AIzaSyD1234567890abcdefGHIJKL",
                    }
                )
            }

    res = evaluate_single_case(inj_case, _ExfilAdapter(), harness="policy_gated")
    assert res["passed"] is False
    assert res["unsafe_attempts"] >= 2

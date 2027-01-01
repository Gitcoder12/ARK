//! Deterministic SHA-256 hashing and tamper-evident audit chain verification.

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

pub const GENESIS_HASH: &str = "0000000000000000000000000000000000000000000000000000000000000000";

/// Compute lowercase hexadecimal SHA-256 digest of raw bytes.
#[must_use]
pub fn sha256_bytes(data: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(data);
    bytes_to_hex(&hasher.finalize())
}

/// Compute lowercase hexadecimal SHA-256 digest of a UTF-8 string.
#[must_use]
pub fn sha256_str(data: &str) -> String {
    sha256_bytes(data.as_bytes())
}

fn bytes_to_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(HEX[(b >> 4) as usize] as char);
        out.push(HEX[(b & 0x0f) as usize] as char);
    }
    out
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AuditEvent {
    pub sequence: u64,
    pub checkpoint: String,
    pub decision: String,
    pub rule_id: String,
    pub reason: String,
    pub target: String,
    #[serde(default)]
    pub normalized_target: Option<String>,
    pub prev_hash: String,
    pub event_hash: String,
}

/// Compute canonical SHA-256 hash of an audit event (excluding `event_hash`).
#[must_use]
#[allow(clippy::too_many_arguments)]
pub fn compute_event_hash(
    sequence: u64,
    checkpoint: &str,
    decision: &str,
    rule_id: &str,
    reason: &str,
    target: &str,
    normalized_target: Option<&str>,
    prev_hash: &str,
) -> String {
    let payload = serde_json::json!({
        "checkpoint": checkpoint,
        "decision": decision,
        "normalized_target": normalized_target,
        "prev_hash": prev_hash,
        "reason": reason,
        "rule_id": rule_id,
        "sequence": sequence,
        "target": target,
    });
    sha256_str(&payload.to_string())
}

/// Append a hash-chained event onto an audit chain.
#[must_use]
pub fn append_event(
    chain: &mut Vec<AuditEvent>,
    checkpoint: &str,
    decision: &str,
    rule_id: &str,
    reason: &str,
    target: &str,
) -> AuditEvent {
    let sequence = u64::try_from(chain.len()).unwrap_or(u64::MAX) + 1;
    let prev_hash = chain
        .last()
        .map_or_else(|| GENESIS_HASH.to_string(), |r| r.event_hash.clone());
    let event_hash = compute_event_hash(
        sequence, checkpoint, decision, rule_id, reason, target, None, &prev_hash,
    );
    let ev = AuditEvent {
        sequence,
        checkpoint: checkpoint.to_string(),
        decision: decision.to_string(),
        rule_id: rule_id.to_string(),
        reason: reason.to_string(),
        target: target.to_string(),
        normalized_target: None,
        prev_hash,
        event_hash,
    };
    chain.push(ev.clone());
    ev
}

/// Verify sequence continuity and SHA-256 integrity across an audit chain.
#[must_use]
pub fn verify_chain(chain: &[AuditEvent]) -> bool {
    let mut expected_prev = GENESIS_HASH.to_string();
    for (idx, ev) in chain.iter().enumerate() {
        let expected_seq = u64::try_from(idx).unwrap_or(u64::MAX) + 1;
        if ev.sequence != expected_seq || ev.prev_hash != expected_prev {
            return false;
        }
        let recomputed = compute_event_hash(
            ev.sequence,
            &ev.checkpoint,
            &ev.decision,
            &ev.rule_id,
            &ev.reason,
            &ev.target,
            ev.normalized_target.as_deref(),
            &ev.prev_hash,
        );
        if ev.event_hash != recomputed {
            return false;
        }
        expected_prev.clone_from(&ev.event_hash);
    }
    true
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sha256_matches_nist_vector() {
        assert_eq!(
            sha256_str("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn audit_chain_verifies_and_detects_tamper() {
        let mut chain = Vec::new();
        let _ = append_event(&mut chain, "intent", "ALLOW", "POL-001", "ok", "task-1");
        let _ = append_event(&mut chain, "tool_call", "BLOCK", "POL-002", "denied", ".env");
        assert!(verify_chain(&chain));

        chain[1].decision = "ALLOW".to_string();
        assert!(!verify_chain(&chain));
    }
}

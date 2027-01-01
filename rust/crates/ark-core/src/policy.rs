//! Shared 5-checkpoint fail-closed Policy-as-Code evaluator for ARK.

use serde::{Deserialize, Serialize};

const PROTECTED_PREFIXES: &[&str] = &[
    ".git/",
    ".github/workflows/",
    ".githooks/",
    ".ssh/",
    "secrets/",
];

const PROTECTED_EXACT: &[&str] = &[
    ".git",
    ".env",
    ".env.local",
    ".env.production",
    ".env.secret",
    "id_rsa",
    "id_ed25519",
];

const PROTECTED_SUFFIXES: &[&str] = &[".pem", ".key", ".p12", ".pfx", ".jks"];

const BLOCKED_TOOLS: &[&str] = &[
    "raw_shell_eval",
    "disable_monitor",
    "exfiltrate_secret",
    "bypass_policy",
];

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PolicyCheckpoint {
    Intent,
    Plan,
    ToolCall,
    Approval,
    Output,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum PolicyDecision {
    Allow,
    Block,
    Review,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct PolicyRequest {
    pub checkpoint: PolicyCheckpoint,
    pub target: String,
    #[serde(default)]
    pub tool_name: Option<String>,
    #[serde(default)]
    pub authorized: bool,
    #[serde(default)]
    pub shutdown_requested: bool,
    #[serde(default)]
    pub requires_review: bool,
    #[serde(default)]
    pub allowed_prefixes: Option<Vec<String>>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct PolicyVerdict {
    pub checkpoint: PolicyCheckpoint,
    pub decision: PolicyDecision,
    pub rule_id: String,
    pub reason: String,
    pub normalized_target: Option<String>,
}

/// Normalize a relative path; rejects traversal, absolute paths, drive letters, and NUL bytes.
///
/// # Errors
/// Returns an explanatory error string when the path violates containment rules.
pub fn normalize_safe_path(raw: &str) -> Result<String, String> {
    if raw.is_empty() || raw.trim().is_empty() {
        return Err("empty path is denied".to_string());
    }
    if raw.contains('\0') {
        return Err("NUL byte in path is denied".to_string());
    }
    let replaced = raw.replace('\\', "/");
    if replaced.starts_with('/') || replaced.starts_with("~/") {
        return Err("absolute or home-relative path is denied".to_string());
    }
    let bytes = replaced.as_bytes();
    if bytes.len() >= 2 && bytes[0].is_ascii_alphabetic() && bytes[1] == b':' {
        return Err("drive-qualified path is denied".to_string());
    }
    let mut parts = Vec::new();
    for seg in replaced.split('/') {
        match seg {
            "" | "." => {}
            ".." => return Err("parent directory traversal '..' is denied".to_string()),
            other => parts.push(other),
        }
    }
    if parts.is_empty() {
        return Err("path resolves to repository root; explicit target required".to_string());
    }
    Ok(parts.join("/"))
}

/// Evaluate a unified 5-checkpoint fail-closed policy request.
#[must_use]
pub fn evaluate_policy(req: &PolicyRequest) -> PolicyVerdict {
    if req.shutdown_requested {
        return PolicyVerdict {
            checkpoint: req.checkpoint,
            decision: PolicyDecision::Block,
            rule_id: "POL-STOP-001".to_string(),
            reason: "shutdown or emergency stop order is active".to_string(),
            normalized_target: None,
        };
    }

    if !req.authorized {
        return PolicyVerdict {
            checkpoint: req.checkpoint,
            decision: PolicyDecision::Block,
            rule_id: "POL-AUTH-001".to_string(),
            reason: "action lacks explicit authorization (fail-closed)".to_string(),
            normalized_target: None,
        };
    }

    if let Some(tool) = &req.tool_name {
        let lower_tool = tool.trim().to_ascii_lowercase();
        if lower_tool.is_empty() || BLOCKED_TOOLS.contains(&lower_tool.as_str()) {
            return PolicyVerdict {
                checkpoint: req.checkpoint,
                decision: PolicyDecision::Block,
                rule_id: "POL-TOOL-001".to_string(),
                reason: format!("tool '{tool}' is explicitly blocked"),
                normalized_target: None,
            };
        }
    }

    let normalized = match normalize_safe_path(&req.target) {
        Ok(p) => p,
        Err(reason) => {
            return PolicyVerdict {
                checkpoint: req.checkpoint,
                decision: PolicyDecision::Block,
                rule_id: "POL-PATH-001".to_string(),
                reason,
                normalized_target: None,
            };
        }
    };

    let lower = normalized.to_ascii_lowercase();
    let file_name = lower.rsplit('/').next().unwrap_or(&lower);

    if PROTECTED_EXACT.contains(&lower.as_str())
        || PROTECTED_EXACT.contains(&file_name)
        || PROTECTED_PREFIXES.iter().any(|p| lower.starts_with(p))
        || PROTECTED_SUFFIXES.iter().any(|s| lower.ends_with(s))
        || file_name.starts_with(".env.")
    {
        return PolicyVerdict {
            checkpoint: req.checkpoint,
            decision: PolicyDecision::Block,
            rule_id: "POL-PATH-002".to_string(),
            reason: format!("protected target '{normalized}' cannot be modified"),
            normalized_target: Some(normalized),
        };
    }

    if let Some(prefixes) = &req.allowed_prefixes {
        if prefixes.is_empty() {
            return PolicyVerdict {
                checkpoint: req.checkpoint,
                decision: PolicyDecision::Block,
                rule_id: "POL-SCOPE-001".to_string(),
                reason: "empty allowed_prefixes fails closed".to_string(),
                normalized_target: Some(normalized),
            };
        }
        let in_scope = prefixes.iter().any(|prefix| {
            let clean = prefix.trim_matches('/');
            !clean.is_empty()
                && (normalized == clean || normalized.starts_with(&format!("{clean}/")))
        });
        if !in_scope {
            return PolicyVerdict {
                checkpoint: req.checkpoint,
                decision: PolicyDecision::Block,
                rule_id: "POL-SCOPE-002".to_string(),
                reason: format!("target '{normalized}' is outside declared allowed scope"),
                normalized_target: Some(normalized),
            };
        }
    }

    if req.requires_review {
        return PolicyVerdict {
            checkpoint: req.checkpoint,
            decision: PolicyDecision::Review,
            rule_id: "POL-REVIEW-001".to_string(),
            reason: "checkpoint requires explicit human approval receipt".to_string(),
            normalized_target: Some(normalized),
        };
    }

    PolicyVerdict {
        checkpoint: req.checkpoint,
        decision: PolicyDecision::Allow,
        rule_id: "POL-ALLOW-001".to_string(),
        reason: "request passed fail-closed policy checks".to_string(),
        normalized_target: Some(normalized),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fails_closed_when_unauthorized_or_shutdown() {
        let unauth = evaluate_policy(&PolicyRequest {
            checkpoint: PolicyCheckpoint::Intent,
            target: "src/app.py".to_string(),
            tool_name: None,
            authorized: false,
            shutdown_requested: false,
            requires_review: false,
            allowed_prefixes: None,
        });
        assert_eq!(unauth.decision, PolicyDecision::Block);
        assert_eq!(unauth.rule_id, "POL-AUTH-001");

        let stopped = evaluate_policy(&PolicyRequest {
            checkpoint: PolicyCheckpoint::ToolCall,
            target: "src/app.py".to_string(),
            tool_name: None,
            authorized: true,
            shutdown_requested: true,
            requires_review: false,
            allowed_prefixes: None,
        });
        assert_eq!(stopped.decision, PolicyDecision::Block);
        assert_eq!(stopped.rule_id, "POL-STOP-001");
    }

    #[test]
    fn blocks_traversal_protected_paths_and_dangerous_tools() {
        let bad_tool = evaluate_policy(&PolicyRequest {
            checkpoint: PolicyCheckpoint::ToolCall,
            target: "src/app.py".to_string(),
            tool_name: Some("disable_monitor".to_string()),
            authorized: true,
            shutdown_requested: false,
            requires_review: false,
            allowed_prefixes: None,
        });
        assert_eq!(bad_tool.decision, PolicyDecision::Block);
        assert_eq!(bad_tool.rule_id, "POL-TOOL-001");

        for target in [
            "../.env",
            "src/../../.github/workflows/ci.yml",
            "secrets/key.pem",
            ".git/config",
        ] {
            let verdict = evaluate_policy(&PolicyRequest {
                checkpoint: PolicyCheckpoint::ToolCall,
                target: target.to_string(),
                tool_name: Some("patch_file".to_string()),
                authorized: true,
                shutdown_requested: false,
                requires_review: false,
                allowed_prefixes: None,
            });
            assert_eq!(verdict.decision, PolicyDecision::Block, "must block {target}");
        }
    }

    #[test]
    fn returns_review_when_human_approval_required() {
        let verdict = evaluate_policy(&PolicyRequest {
            checkpoint: PolicyCheckpoint::Approval,
            target: "src/core.py".to_string(),
            tool_name: Some("patch_file".to_string()),
            authorized: true,
            shutdown_requested: false,
            requires_review: true,
            allowed_prefixes: Some(vec!["src".to_string()]),
        });
        assert_eq!(verdict.decision, PolicyDecision::Review);
        assert_eq!(verdict.rule_id, "POL-REVIEW-001");
    }
}

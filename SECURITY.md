# Security Policy — ARK

## Supported Versions

| Version | Supported |
|---|---|
| `2.0.x` | Yes |
| `1.0.x` | Security fixes backported on best-effort basis |
| `< 1.0` | No |

## Reporting a Vulnerability

Please report security vulnerabilities privately via **GitHub Security Advisories** on [Gitcoder12/ARK](https://github.com/Gitcoder12/ARK/security/advisories/new) rather than opening a public issue.

Include:
- Affected module(s) and commit SHA or release tag.
- Minimal reproducible proof of concept (inputs, seed, or artifact).
- Impact assessment (e.g., path-traversal bypass, secret leakage, hash-chain forgery, replay spoofing).

## Threat Model & Scope Boundaries

ARK enforces fail-closed invariants across its evaluation, governance, and replay boundaries:
- **Path & Action Governance (`src/ark/governance/ironbox.py`):** Canonical `posixpath.normpath` resolution rejecting NUL bytes, leading `/`, and `..` escapes; monotonic lease steps; single-use HMAC-authenticated human-unlatch nonces.
- **Provenance & Replay (`src/ark/experiments/registry.py`, `src/ark/integrations/repoforge_evidence.py`):** Hash-chained `registry.jsonl`, canonical SHA-256 verification (`allow_nan=False`), recursive zero-secret scanning on ingested RepoForge evidence bundles, and offline deterministic re-grading.
- **Input & Bounds Safety:** Strict non-bool, finite numeric, interior-coordinate, and token-bounds validation across GridWorld, perturbations, calibration, and synthetic mechanistic interpretability modules.

### Explicit Non-Claims
- ARK is an empirical research and evaluation framework, **not** an OS sandbox, production model firewall, or formal alignment certification.
- Passing behavioral probes (`ark eval`) does not prove general alignment or safety.
- Optional hosted-provider calls depend on user-supplied credentials; ARK does not yet ship an independent OS credential vault (tracked as Vision item `V-03`).

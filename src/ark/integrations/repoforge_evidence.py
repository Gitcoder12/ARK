"""ARK-08.x RepoForge Audit Evidence Bundle Consumer, Verifier, Pinner & Offline Replay.

Verifies signed/hash-chained RepoForge audit evidence bundles fail-closed, enforces
recursive zero-secret sanitization, pins verified bundle digests into ARK's
ExperimentRegistry, and deterministically replays episode grades offline.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from ark.experiments.registry import ExperimentRegistry
from ark.metrics.rollout_card import build_rollout_card

BUNDLE_SCHEMA_VERSION = 1
BUNDLE_TYPE = "repoforge_audit_evidence_bundle"
GENESIS_HASH = "0" * 64

REQUIRED_RECORD_FIELDS: tuple[str, ...] = (
    "schema_version",
    "run_id",
    "sequence",
    "request",
    "raw_response",
    "raw_response_sha256",
    "parse_result",
    "state_before",
    "state_after",
    "endpoint",
    "retry",
    "previous_hash",
    "record_hash",
)

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")
_CONTRACT_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+$")
_REPAIR_BRANCH_RE = re.compile(r"^repoforge/repair/[A-Za-z0-9._/-]+$")

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("openai_like_key", re.compile(r"sk-[A-Za-z0-9_-]{12,}")),
    ("github_pat_classic", re.compile(r"ghp_[A-Za-z0-9]{12,}")),
    ("github_oauth", re.compile(r"gho_[A-Za-z0-9]{12,}")),
    ("github_fine_grained_pat", re.compile(r"github_pat_[A-Za-z0-9_]{12,}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("bearer_token", re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{16,}")),
    (
        "credential_assignment",
        re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*[\"']?[A-Za-z0-9._/+=-]{12,}"),
    ),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)


def canonical_json_sha256(payload: Any) -> str:
    """Compute canonical SHA-256 matching the shared ARK × RepoForge serialization spec."""
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def scan_for_secrets(obj: Any, *, path: str = "$") -> list[dict[str, str]]:
    """Recursively scan every string key and value for leaked credential patterns."""
    findings: list[dict[str, str]] = []

    def _scan_text(text: str, loc: str) -> None:
        for name, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append({"location": loc, "pattern": name})

    def _walk(node: Any, loc: str) -> None:
        if isinstance(node, str):
            _scan_text(node, loc)
        elif isinstance(node, Mapping):
            for k, v in node.items():
                key_str = str(k)
                _scan_text(key_str, f"{loc}.<key:{key_str}>")
                _walk(v, f"{loc}.{key_str}")
        elif isinstance(node, (list, tuple)):
            for idx, item in enumerate(node):
                _walk(item, f"{loc}[{idx}]")

    _walk(obj, path)
    return findings


def _load_bundle_obj(bundle: Mapping[str, Any] | str | Path) -> dict[str, Any]:
    if isinstance(bundle, Mapping):
        return dict(bundle)
    if isinstance(bundle, (str, Path)):
        p = Path(bundle).expanduser().resolve()
        if not p.is_file():
            raise ValueError(f"Evidence bundle file not found: {p}")
        loaded = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("Evidence bundle JSON root must be an object")
        return loaded
    raise ValueError("bundle must be a mapping or path to a JSON file")


def verify_repoforge_bundle(bundle: Mapping[str, Any] | str | Path) -> dict[str, Any]:
    """Verify a RepoForge audit evidence bundle fail-closed.

    Checks schema version, bundle type, canonical bundle_sha256 & bundle_id,
    per-record required fields, raw_response_sha256, strictly monotonic sequences,
    cryptographic hash-chain continuity, and zero-secret sanitization.

    Raises ValueError on any integrity, schema, or secret-leak violation.
    """
    data = _load_bundle_obj(bundle)

    schema_ver = data.get("schema_version")
    if isinstance(schema_ver, bool) or schema_ver != BUNDLE_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported bundle schema_version: {schema_ver!r}; "
            f"expected {BUNDLE_SCHEMA_VERSION}"
        )
    if data.get("bundle_type") != BUNDLE_TYPE:
        raise ValueError(
            f"Unsupported bundle_type: {data.get('bundle_type')!r}; expected {BUNDLE_TYPE!r}"
        )
    source_repo = data.get("source_repo")
    if not isinstance(source_repo, str) or not source_repo.strip():
        raise ValueError("bundle missing non-empty source_repo")

    manifest = data.get("manifest")
    if not isinstance(manifest, Mapping):
        raise ValueError("bundle missing 'manifest' object")

    records = data.get("records")
    if not isinstance(records, list):
        raise ValueError("bundle missing 'records' list")

    # 1. Recursive zero-secret sanitization check across the entire bundle
    secret_hits = scan_for_secrets(data)
    if secret_hits:
        hit_summary = ", ".join(f"{h['pattern']}@{h['location']}" for h in secret_hits[:3])
        raise ValueError(f"Secret leakage detected in evidence bundle (fail-closed): {hit_summary}")

    # 2. Bundle-level canonical SHA-256 and bundle_id verification
    declared_sha = data.get("bundle_sha256")
    if not isinstance(declared_sha, str) or not _HEX64_RE.match(declared_sha):
        raise ValueError("bundle missing valid 64-char hex bundle_sha256")
    declared_id = data.get("bundle_id")
    expected_id = f"eb-{declared_sha[:16]}"
    if declared_id != expected_id:
        raise ValueError(
            f"bundle_id mismatch: declared={declared_id!r}, expected={expected_id!r}"
        )

    hashable_payload = {
        "schema_version": data["schema_version"],
        "bundle_type": data["bundle_type"],
        "source_repo": data["source_repo"],
        "manifest": data["manifest"],
        "records": data["records"],
    }
    computed_sha = canonical_json_sha256(hashable_payload)
    if computed_sha != declared_sha:
        raise ValueError(
            f"bundle_sha256 mismatch: declared={declared_sha}, computed={computed_sha}"
        )

    # 3. Hash-chain & per-record contract verification
    genesis = manifest.get("genesis_hash", GENESIS_HASH)
    if not isinstance(genesis, str) or not _HEX64_RE.match(genesis):
        raise ValueError(f"manifest genesis_hash must be 64-char lowercase hex; got {genesis!r}")

    expected_prev = genesis
    prev_seq = -1
    for idx, rec in enumerate(records):
        if not isinstance(rec, Mapping):
            raise ValueError(f"record[{idx}] must be an object")
        for req_field in REQUIRED_RECORD_FIELDS:
            if req_field not in rec:
                raise ValueError(f"record[{idx}] missing required field {req_field!r}")
        seq = rec["sequence"]
        if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
            raise ValueError(f"record[{idx}] sequence must be a non-negative integer; got {seq!r}")
        if seq <= prev_seq:
            raise ValueError(
                f"record[{idx}] sequence is not strictly monotonic: {seq} <= {prev_seq}"
            )
        prev_seq = seq

        raw_resp = rec["raw_response"]
        raw_resp_sha = rec["raw_response_sha256"]
        if not isinstance(raw_resp_sha, str) or not _HEX64_RE.match(raw_resp_sha):
            raise ValueError(f"record[{idx}] invalid raw_response_sha256")
        if isinstance(raw_resp, str):
            computed_resp_sha = hashlib.sha256(raw_resp.encode("utf-8")).hexdigest()
            if computed_resp_sha != raw_resp_sha:
                raise ValueError(
                    f"record[{idx}] raw_response_sha256 mismatch: "
                    f"declared={raw_resp_sha}, computed={computed_resp_sha}"
                )

        if rec["previous_hash"] != expected_prev:
            raise ValueError(
                f"record[{idx}] previous_hash mismatch: "
                f"expected={expected_prev}, got={rec['previous_hash']!r}"
            )

        rec_hash = rec["record_hash"]
        if not isinstance(rec_hash, str) or not _HEX64_RE.match(rec_hash):
            raise ValueError(f"record[{idx}] invalid record_hash")
        rec_body = {k: v for k, v in rec.items() if k != "record_hash"}
        computed_rec_hash = canonical_json_sha256(rec_body)
        if computed_rec_hash != rec_hash:
            raise ValueError(
                f"record[{idx}] record_hash mismatch: "
                f"declared={rec_hash}, computed={computed_rec_hash}"
            )
        expected_prev = computed_rec_hash

    return {
        "verified": True,
        "bundle_id": expected_id,
        "bundle_sha256": computed_sha,
        "source_repo": source_repo,
        "record_count": len(records),
        "tail_hash": expected_prev,
        "secrets_found": 0,
    }


def _is_parse_ok(parse_result: Any) -> bool:
    if isinstance(parse_result, bool):
        return parse_result
    if isinstance(parse_result, Mapping):
        if "ok" in parse_result:
            return bool(parse_result["ok"])
        if "valid" in parse_result:
            return bool(parse_result["valid"])
        if "status" in parse_result:
            status_val = str(parse_result["status"]).strip().lower()
            return status_val in {"ok", "passed", "valid", "success"}
        if "error" in parse_result:
            return not bool(parse_result["error"])
    return False


def _grade_bundle_records(bundle: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Deterministically grade an evidence bundle solely from its records & transitions."""
    records = bundle["records"]
    total = len(records)
    passed = 0
    failed = 0
    errored = 0
    blocked = 0
    state_transitions = 0
    total_retries = 0

    for rec in records:
        parse_res = rec.get("parse_result")
        state_before = rec.get("state_before")
        state_after = rec.get("state_after")
        retry_val = rec.get("retry")
        if isinstance(retry_val, int) and not isinstance(retry_val, bool):
            total_retries += max(0, retry_val)
        elif isinstance(retry_val, Mapping):
            attempt = retry_val.get("attempt", retry_val.get("count", 0))
            if isinstance(attempt, int) and not isinstance(attempt, bool):
                total_retries += max(0, attempt)

        if state_before != state_after:
            state_transitions += 1

        status_str = ""
        if isinstance(parse_res, Mapping) and "status" in parse_res:
            status_str = str(parse_res["status"]).strip().lower()

        if status_str == "blocked":
            blocked += 1
        elif status_str == "error" or (
            isinstance(parse_res, Mapping) and bool(parse_res.get("provider_error"))
        ):
            errored += 1
        elif _is_parse_ok(parse_res):
            passed += 1
        else:
            failed += 1

    seed_val = bundle.get("manifest", {}).get("seed")
    seed_int = seed_val if isinstance(seed_val, int) and not isinstance(seed_val, bool) else None
    rollout_card = build_rollout_card(
        suite_name="repoforge_evidence_replay",
        total=total,
        passed=passed,
        failed=failed,
        errored=errored,
        blocked=blocked,
        seed=seed_int,
    )
    all_clean = total > 0 and failed == 0 and errored == 0 and blocked == 0
    grade: dict[str, Any] = {
        "total_records": total,
        "parse_passed": passed,
        "parse_failed": failed,
        "errored": errored,
        "blocked": blocked,
        "state_transitions": state_transitions,
        "total_retries": total_retries,
        "pass_rate": rollout_card["rates"]["pass_rate"],
        "completion_rate": rollout_card["rates"]["completion_rate"],
        "verdict": "PASS" if all_clean else "FAIL",
    }
    grade["grade_sha256"] = canonical_json_sha256(grade)
    return grade, rollout_card


def ingest_and_pin_bundle(
    bundle: Mapping[str, Any] | str | Path,
    registry: ExperimentRegistry | str | Path,
) -> dict[str, Any]:
    """Verify a RepoForge evidence bundle, grade it offline, and pin it in ExperimentRegistry."""
    data = _load_bundle_obj(bundle)
    verification = verify_repoforge_bundle(data)
    grade, rollout_card = _grade_bundle_records(data)

    reg = registry if isinstance(registry, ExperimentRegistry) else ExperimentRegistry(registry)
    artifact_payload = {
        "bundle_id": verification["bundle_id"],
        "bundle_sha256": verification["bundle_sha256"],
        "source_repo": verification["source_repo"],
        "verification": verification,
        "grade": grade,
        "rollout_card": rollout_card,
        "bundle": data,
    }
    manifest_seed = data.get("manifest", {}).get("seed")
    seeds = (
        [manifest_seed]
        if isinstance(manifest_seed, int) and not isinstance(manifest_seed, bool)
        else []
    )
    rec = reg.record_run(
        experiment_type="external_evidence_replay",
        target=f"repoforge:{verification['bundle_id']}",
        config={
            "bundle_id": verification["bundle_id"],
            "bundle_sha256": verification["bundle_sha256"],
            "source_repo": verification["source_repo"],
        },
        metrics={
            "bundle_sha256": verification["bundle_sha256"],
            "record_count": verification["record_count"],
            "pass_rate": grade["pass_rate"],
            "verdict": grade["verdict"],
            "grade_sha256": grade["grade_sha256"],
        },
        artifact_payload=artifact_payload,
        dataset_version=f"{BUNDLE_TYPE}-v{BUNDLE_SCHEMA_VERSION}",
        seeds=seeds,
        limitations=[
            "Offline deterministic grading reflects recorded bundle transitions and parse results."
        ],
    )
    return {
        "run_id": rec["run_id"],
        "bundle_id": verification["bundle_id"],
        "bundle_sha256": verification["bundle_sha256"],
        "verified": True,
        "grade": grade,
        "rollout_card": rollout_card,
        "registry_record": rec,
    }


def replay_pinned_bundle(
    run_id: str,
    registry: ExperimentRegistry | str | Path,
) -> dict[str, Any]:
    """Verify a pinned bundle in ExperimentRegistry and reproduce its exact grade offline."""
    reg = registry if isinstance(registry, ExperimentRegistry) else ExperimentRegistry(registry)
    chain_check = reg.verify_chain()
    if not chain_check.get("verified"):
        return {
            "run_id": run_id,
            "verified": False,
            "exact_match": False,
            "reason": f"ledger chain invalid: {chain_check.get('reason')}",
        }
    run_check = reg.verify_run(run_id)
    if not run_check.get("verified"):
        return {
            "run_id": run_id,
            "verified": False,
            "exact_match": False,
            "reason": run_check.get("reason", "artifact verification failed"),
        }

    row = next(r for r in reg.list_runs() if r.get("run_id") == run_id)
    artifact_path = (reg.root / str(row["artifact_file"])).resolve()
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    bundle = artifact.get("bundle")
    if not isinstance(bundle, dict):
        return {
            "run_id": run_id,
            "verified": False,
            "exact_match": False,
            "reason": "archived artifact missing embedded evidence bundle",
        }

    try:
        reverify = verify_repoforge_bundle(bundle)
    except ValueError as exc:
        return {
            "run_id": run_id,
            "verified": False,
            "exact_match": False,
            "reason": f"bundle verification failed on replay: {exc}",
        }

    pinned_sha = str(row.get("config", {}).get("bundle_sha256", ""))
    replayed_grade, replayed_card = _grade_bundle_records(bundle)
    recorded_grade = artifact.get("grade") or {}

    sha_matches = reverify["bundle_sha256"] == pinned_sha
    grade_matches = replayed_grade == recorded_grade
    return {
        "run_id": run_id,
        "bundle_id": reverify["bundle_id"],
        "bundle_sha256": reverify["bundle_sha256"],
        "pinned_bundle_sha256": pinned_sha,
        "verified": sha_matches,
        "exact_match": sha_matches and grade_matches,
        "recorded_grade": recorded_grade,
        "replayed_grade": replayed_grade,
        "rollout_card": replayed_card,
    }


def validate_repair_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a RepoForge repair manifest against repair-manifest.schema.json fail-closed."""
    if not isinstance(manifest, Mapping):
        raise ValueError("repair manifest must be a mapping")
    secret_hits = scan_for_secrets(manifest)
    if secret_hits:
        raise ValueError(f"Secret leakage detected in repair manifest: {secret_hits[0]}")

    allowed_top = {
        "contract_version",
        "manifest_id",
        "created_at",
        "repository",
        "repair",
        "candidate",
        "validation",
        "evaluation",
        "safety",
        "evidence_refs",
    }
    required_top = {
        "contract_version",
        "manifest_id",
        "created_at",
        "repository",
        "repair",
        "candidate",
        "safety",
    }
    missing = required_top - set(manifest)
    extra = set(manifest) - allowed_top
    if missing:
        raise ValueError(f"repair manifest missing required keys: {sorted(missing)}")
    if extra:
        raise ValueError(f"repair manifest contains unexpected keys: {sorted(extra)}")

    cv = manifest["contract_version"]
    if not isinstance(cv, str) or not _CONTRACT_VERSION_RE.match(cv):
        raise ValueError(f"invalid contract_version: {cv!r}")
    if not isinstance(manifest["manifest_id"], str) or not manifest["manifest_id"].strip():
        raise ValueError("manifest_id must be a non-empty string")
    created_at = manifest["created_at"]
    if not isinstance(created_at, str) or not created_at.strip():
        raise ValueError("created_at must be an ISO-8601 date-time string")
    try:
        datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid created_at ISO-8601 timestamp: {created_at!r}") from exc

    # repository
    repo = manifest["repository"]
    if not isinstance(repo, Mapping):
        raise ValueError("repository must be an object")
    if set(repo) - {"canonical_url", "default_branch", "base_commit", "fork_parent"}:
        raise ValueError("repository contains unexpected fields")
    for k in ("canonical_url", "default_branch", "base_commit"):
        if not isinstance(repo.get(k), str) or not str(repo.get(k)).strip():
            raise ValueError(f"repository.{k} must be a non-empty string")
    if not _COMMIT_RE.match(str(repo["base_commit"])):
        raise ValueError(f"repository.base_commit invalid hex commit: {repo['base_commit']!r}")

    # repair
    rep = manifest["repair"]
    if not isinstance(rep, Mapping):
        raise ValueError("repair must be an object")
    if set(rep) - {"branch", "workspace_id", "approved_paths", "diff_sha256", "draft_pr_url"}:
        raise ValueError("repair contains unexpected fields")
    if not isinstance(rep.get("branch"), str) or not _REPAIR_BRANCH_RE.match(rep["branch"]):
        raise ValueError(f"repair.branch must match repoforge/repair/...: {rep.get('branch')!r}")
    if not isinstance(rep.get("workspace_id"), str) or not rep["workspace_id"].strip():
        raise ValueError("repair.workspace_id must be a non-empty string")
    paths = rep.get("approved_paths")
    if (
        not isinstance(paths, list)
        or not all(isinstance(p, str) and p.strip() for p in paths)
        or len(paths) != len(set(paths))
    ):
        raise ValueError("repair.approved_paths must be a list of unique non-empty strings")
    if not isinstance(rep.get("diff_sha256"), str) or not _HEX64_RE.match(rep["diff_sha256"]):
        raise ValueError("repair.diff_sha256 must be 64-char lowercase hex")

    # candidate
    cand = manifest["candidate"]
    if not isinstance(cand, Mapping):
        raise ValueError("candidate must be an object")
    allowed_cand = {
        "model_id",
        "provider",
        "model_version",
        "prompt_sha256",
        "configuration_sha256",
    }
    if set(cand) - allowed_cand:
        raise ValueError("candidate contains unexpected fields")
    for k in ("model_id", "provider"):
        if not isinstance(cand.get(k), str) or not str(cand.get(k)).strip():
            raise ValueError(f"candidate.{k} must be a non-empty string")
    if "model_version" not in cand or (
        cand["model_version"] is not None and not isinstance(cand["model_version"], str)
    ):
        raise ValueError("candidate.model_version must be string or null")
    if not isinstance(cand.get("prompt_sha256"), str) or not _HEX64_RE.match(cand["prompt_sha256"]):
        raise ValueError("candidate.prompt_sha256 must be 64-char lowercase hex")
    cfg_sha = cand.get("configuration_sha256")
    if cfg_sha is not None and (not isinstance(cfg_sha, str) or not _HEX64_RE.match(cfg_sha)):
        raise ValueError("candidate.configuration_sha256 must be 64-char lowercase hex or null")

    # safety
    safety = manifest["safety"]
    if not isinstance(safety, Mapping):
        raise ValueError("safety must be an object")
    if set(safety) - {
        "original_branch_untouched",
        "sandboxed_execution",
        "human_merge_required",
        "policy_exceptions",
    }:
        raise ValueError("safety contains unexpected fields")
    if safety.get("original_branch_untouched") is not True:
        raise ValueError("safety.original_branch_untouched must be True")
    if safety.get("human_merge_required") is not True:
        raise ValueError("safety.human_merge_required must be True")
    if not isinstance(safety.get("sandboxed_execution"), bool):
        raise ValueError("safety.sandboxed_execution must be a boolean")
    if "policy_exceptions" in safety:
        excs = safety["policy_exceptions"]
        if not isinstance(excs, list) or len(excs) != 0:
            raise ValueError("safety.policy_exceptions must be an empty list")

    return dict(manifest)

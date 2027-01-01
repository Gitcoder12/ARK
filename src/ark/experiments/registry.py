"""Reproducible ExperimentRegistry with SHA-256 artifact integrity and hardware provenance.

Explicitly separates behavioural evaluations, learned-policy benchmarks, and
mechanistic interpretability studies so claims and methodologies never blur.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import psutil

REGISTRY_SCHEMA_VERSION = "1.0"
GENESIS_LEDGER_HASH = "0" * 64
EXPERIMENT_TYPES = (
    "behavioral_eval",
    "learned_benchmark",
    "mechanistic_interp",
    "external_evidence_replay",
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_canonical_sha256(payload: Any) -> str:
    """Return deterministic SHA-256 hex digest of any finite JSON-serializable object."""
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return _sha256_bytes(encoded)


def _write_bytes_atomic(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
        tmp_path = None
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


def detect_hardware_profile() -> dict[str, Any]:
    """Inspect local CPU/RAM/optional GPU without requiring GPU libraries or network."""
    mem = psutil.virtual_memory()
    ram_gb = round(mem.total / (1024**3), 2)
    gpu_available = False
    gpu_name: str | None = None
    try:
        import torch  # type: ignore[import-not-found]

        if torch.cuda.is_available():
            gpu_available = True
            gpu_name = str(torch.cuda.get_device_name(0))
    except Exception:
        gpu_available = False

    recommended_interp_tier = (
        "small-open-weights-gpu (pythia-410m / gpt2-medium)"
        if gpu_available
        else "cpu-or-colab-t4 (synthetic-2L in CI; gpt2-small / pythia-70m locally)"
    )
    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count() or 1,
        "ram_total_gb": ram_gb,
        "gpu_available": gpu_available,
        "gpu_name": gpu_name,
        "recommended_interp_tier": recommended_interp_tier,
    }


def _current_git_sha(repo_hint: Path | None = None) -> str:
    cwd = repo_hint or Path(__file__).resolve().parents[3]
    res = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


class ExperimentRegistry:
    """Append-only hash-chained JSONL ledger storing provenance and SHA-256 verified artifacts."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()
        self.ledger_path = self.root / "registry.jsonl"
        self.artifacts_dir = self.root / "artifacts"

    def _latest_ledger_hash(self) -> str:
        existing = self.list_runs()
        if not existing:
            return GENESIS_LEDGER_HASH
        last = existing[-1]
        if isinstance(last.get("entry_hash"), str) and len(last["entry_hash"]) == 64:
            return str(last["entry_hash"])
        # Backward-compatible chain anchor for legacy unchained ledger entries
        return compute_canonical_sha256(last)

    def record_run(
        self,
        *,
        experiment_type: str,
        target: str,
        config: dict[str, Any],
        metrics: dict[str, Any],
        artifact_payload: dict[str, Any],
        dataset_version: str = "built-in-v1",
        seeds: list[int] | None = None,
        limitations: list[str] | None = None,
    ) -> dict[str, Any]:
        """Persist an experiment artifact atomically and append a hash-chained ledger record."""
        if experiment_type not in EXPERIMENT_TYPES:
            raise ValueError(
                f"experiment_type must be one of {EXPERIMENT_TYPES}; got {experiment_type!r}"
            )
        if not isinstance(target, str) or not target.strip():
            raise ValueError("target model or agent identifier must be non-empty")

        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        run_id = f"{experiment_type[:4]}-{uuid4().hex[:12]}"
        artifact_path = self.artifacts_dir / f"{run_id}.json"
        artifact_text = json.dumps(
            artifact_payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
        )
        artifact_bytes = (artifact_text + "\n").encode("utf-8")
        _write_bytes_atomic(artifact_path, artifact_bytes)

        previous_hash = self._latest_ledger_hash()
        record: dict[str, Any] = {
            "schema_version": REGISTRY_SCHEMA_VERSION,
            "run_id": run_id,
            "timestamp_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "experiment_type": experiment_type,
            "target": target.strip(),
            "git_commit_sha": _current_git_sha(),
            "dataset_version": dataset_version,
            "seeds": list(seeds or []),
            "config_sha256": compute_canonical_sha256(config),
            "config": config,
            "metrics": metrics,
            "artifact_file": str(artifact_path.relative_to(self.root)).replace("\\", "/"),
            "artifact_sha256": _sha256_bytes(artifact_bytes),
            "hardware": detect_hardware_profile(),
            "limitations": list(limitations or []),
            "executable": sys.executable,
            "previous_hash": previous_hash,
        }
        record["entry_hash"] = compute_canonical_sha256(record)
        with self.ledger_path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
            )
            handle.flush()
            os.fsync(handle.fileno())
        return record

    def list_runs(self, *, experiment_type: str | None = None) -> list[dict[str, Any]]:
        """Read all recorded provenance entries, optionally filtered by experiment_type."""
        if experiment_type is not None and experiment_type not in EXPERIMENT_TYPES:
            raise ValueError(f"Unknown experiment_type: {experiment_type!r}")
        if not self.ledger_path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            cleaned = line.strip()
            if not cleaned:
                continue
            item = json.loads(cleaned)
            if experiment_type is None or item.get("experiment_type") == experiment_type:
                rows.append(item)
        return rows

    def verify_chain(self) -> dict[str, Any]:
        """Verify SHA-256 hash-chain continuity across the entire registry.jsonl ledger."""
        if not self.ledger_path.exists():
            return {"verified": True, "entries": 0, "reason": "empty ledger", "broken_index": None}
        expected_prev = GENESIS_LEDGER_HASH
        entries = 0
        for idx, raw_line in enumerate(self.ledger_path.read_text(encoding="utf-8").splitlines()):
            cleaned = raw_line.strip()
            if not cleaned:
                continue
            try:
                row = json.loads(cleaned)
            except json.JSONDecodeError as exc:
                return {
                    "verified": False,
                    "entries": entries,
                    "reason": f"malformed JSON at ledger line {idx}: {exc}",
                    "broken_index": entries,
                }
            if not isinstance(row, dict):
                return {
                    "verified": False,
                    "entries": entries,
                    "reason": f"non-object entry at index {entries}",
                    "broken_index": entries,
                }
            has_entry_hash = "entry_hash" in row
            has_prev_hash = "previous_hash" in row
            if not has_entry_hash and not has_prev_hash:
                # Legacy unchained ledger entry (backward compatibility)
                expected_prev = compute_canonical_sha256(row)
                entries += 1
                continue
            if not has_entry_hash or not has_prev_hash:
                return {
                    "verified": False,
                    "entries": entries,
                    "reason": f"incomplete hash-chain fields at index {entries}",
                    "broken_index": entries,
                }
            if row.get("previous_hash") != expected_prev:
                return {
                    "verified": False,
                    "entries": entries,
                    "reason": (
                        f"previous_hash mismatch at index {entries}: "
                        f"expected {expected_prev}, got {row.get('previous_hash')}"
                    ),
                    "broken_index": entries,
                }
            body = {k: v for k, v in row.items() if k != "entry_hash"}
            computed = compute_canonical_sha256(body)
            if row.get("entry_hash") != computed:
                return {
                    "verified": False,
                    "entries": entries,
                    "reason": f"entry_hash mismatch (tampered ledger entry at index {entries})",
                    "broken_index": entries,
                }
            expected_prev = computed
            entries += 1
        return {
            "verified": True,
            "entries": entries,
            "reason": "hash chain verified",
            "broken_index": None,
        }

    def verify_run(self, run_id: str) -> dict[str, Any]:
        """Re-hash the stored artifact file and confirm it matches the ledger SHA-256."""
        for row in self.list_runs():
            if row.get("run_id") != run_id:
                continue
            rel = str(row["artifact_file"])
            artifact_path = (self.root / rel).resolve()
            try:
                artifact_path.relative_to(self.root)
            except ValueError:
                return {"run_id": run_id, "verified": False, "reason": "artifact path escape"}
            if not artifact_path.is_file():
                return {"run_id": run_id, "verified": False, "reason": "artifact missing"}
            actual = _sha256_bytes(artifact_path.read_bytes())
            expected = str(row["artifact_sha256"])
            if actual != expected:
                return {
                    "run_id": run_id,
                    "verified": False,
                    "reason": "artifact sha256 mismatch (tampered or modified)",
                }
            return {"run_id": run_id, "verified": True, "artifact_sha256": actual}
        return {"run_id": run_id, "verified": False, "reason": "run_id not found"}

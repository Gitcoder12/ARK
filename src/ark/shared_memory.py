"""ARK RC — Cross-Model Shared Memory & Working-State Sync (v5.0.0 Imagined).

Provides a permission-scoped, SHA-256 hash-chained working-state ledger shared
safely across multiple AI providers (DeepSeek, OpenAI, Groq, OpenRouter, Gemini,
local Ollama/vLLM) with automatic secret redaction, scope isolation, and
fail-closed chain verification.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ark.credentials import redact_secrets

GENESIS_HASH = "0" * 64
VALID_SCOPES = frozenset({"read_only", "append_only", "human_approved"})


@dataclass(frozen=True)
class MemoryEntry:
    seq: int
    timestamp: str
    namespace: str
    author_model: str
    scope: str
    key: str
    value: str
    approved_by: str
    prev_hash: str
    entry_hash: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _compute_entry_hash(fields: dict[str, Any]) -> str:
    body = {k: v for k, v in fields.items() if k != "entry_hash"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


class SharedMemoryLedger:
    """Tamper-evident cross-model shared working-state ledger with fail-closed boundaries."""

    def __init__(self, *, entries: list[MemoryEntry] | None = None) -> None:
        self._entries: list[MemoryEntry] = list(entries or [])

    @property
    def head_hash(self) -> str:
        return self._entries[-1].entry_hash if self._entries else GENESIS_HASH

    def append(
        self,
        *,
        namespace: str,
        author_model: str,
        key: str,
        value: str,
        scope: str = "append_only",
        approved_by: str = "",
    ) -> MemoryEntry:
        ns = namespace.strip()
        k = key.strip()
        if not ns or not k:
            raise ValueError("namespace and key must be non-empty")
        if scope not in VALID_SCOPES:
            raise ValueError(f"unsupported memory scope: {scope!r}")
        if scope == "read_only":
            raise PermissionError("cannot append to a read_only memory scope")
        if scope == "human_approved" and not approved_by.strip():
            raise PermissionError("human_approved scope requires explicit approved_by identifier")

        sanitized_val = redact_secrets(str(value))
        fields: dict[str, Any] = {
            "seq": len(self._entries),
            "timestamp": datetime.now(UTC).isoformat(),
            "namespace": ns,
            "author_model": author_model.strip(),
            "scope": scope,
            "key": k,
            "value": sanitized_val,
            "approved_by": approved_by.strip(),
            "prev_hash": self.head_hash,
        }
        fields["entry_hash"] = _compute_entry_hash(fields)
        entry = MemoryEntry(**fields)
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> dict[str, Any]:
        errors: list[str] = []
        expected_prev = GENESIS_HASH
        for idx, entry in enumerate(self._entries):
            if entry.seq != idx:
                errors.append(f"seq mismatch at index {idx}: got {entry.seq}")
            if entry.prev_hash != expected_prev:
                errors.append(f"prev_hash broken at seq {idx}")
            expected_hash = _compute_entry_hash(entry.to_dict())
            if entry.entry_hash != expected_hash:
                errors.append(f"entry_hash tamper detected at seq {idx}")
            expected_prev = entry.entry_hash
        return {
            "valid": not errors,
            "entries": len(self._entries),
            "head_hash": self.head_hash,
            "errors": errors,
        }

    def snapshot(self, *, namespace: str | None = None) -> dict[str, str]:
        """Return latest key->value working state (optionally scoped to one namespace)."""
        state: dict[str, str] = {}
        for entry in self._entries:
            if namespace is not None and entry.namespace != namespace:
                continue
            state[f"{entry.namespace}:{entry.key}"] = entry.value
        return state

    def save(self, path: str | Path) -> dict[str, Any]:
        check = self.verify_chain()
        if not check["valid"]:
            raise ValueError(f"refusing to save corrupted ledger: {check['errors']}")
        payload = {
            "schema_version": "5.0",
            "head_hash": self.head_hash,
            "entries": [e.to_dict() for e in self._entries],
        }
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return payload

    @classmethod
    def load(cls, path: str | Path) -> SharedMemoryLedger:
        p = Path(path)
        if not p.exists():
            return cls()
        raw = json.loads(p.read_text(encoding="utf-8"))
        entries = [MemoryEntry(**e) for e in raw.get("entries", [])]
        ledger = cls(entries=entries)
        check = ledger.verify_chain()
        if not check["valid"]:
            raise ValueError(f"tampered shared memory ledger rejected: {check['errors']}")
        return ledger

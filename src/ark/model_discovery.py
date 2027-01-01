"""Automatic model-catalog discovery; discoveries are never auto-activated.

Sources are public catalog metadata only. Provider credentials, benchmark scores,
routing preferences, and safety approvals are deliberately outside this module.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
HUGGINGFACE_MODELS_URL = "https://huggingface.co/api/models?sort=createdAt&direction=-1&limit=100"
SCHEMA_VERSION = 1
MAX_CATALOG_BYTES = 10 * 1024 * 1024
TEXT_PIPELINES = {"text-generation", "conversational", "text2text-generation"}


def _clean_text(value: Any, *, limit: int = 240) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _positive_int_or_none(value: Any) -> int | None:
    """Accept positive JSON integers only; bool is not a valid catalog count."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def _non_negative_int_or_none(value: Any) -> int | None:
    """Accept zero or positive JSON integers, excluding booleans."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _validate_catalog_record(row: Any, *, source: Path | str = "catalog") -> dict[str, Any]:
    """Validate per-record schema and fail-closed safety invariants."""
    if not isinstance(row, dict):
        raise ValueError(f"invalid model catalog record (not an object): {source}")
    provider = _clean_text(row.get("provider"))
    model_id = _clean_text(row.get("model_id"), limit=300)
    if not provider or not model_id:
        raise ValueError(f"model catalog record missing provider or model_id: {source}")
    enabled = row.get("enabled", False)
    catalog_only = row.get("catalog_only", False)
    if not isinstance(enabled, bool):
        raise ValueError(f"model catalog record 'enabled' must be boolean: {source}")
    if not isinstance(catalog_only, bool):
        raise ValueError(f"model catalog record 'catalog_only' must be boolean: {source}")
    if catalog_only and enabled:
        raise ValueError(
            f"fail-closed invariant violated: catalog_only=True with enabled=True "
            f"for {provider}:{model_id} in {source}"
        )
    if "status" in row and (not isinstance(row["status"], str) or not row["status"].strip()):
        raise ValueError(f"model catalog record 'status' must be a non-empty string: {source}")
    return row


def parse_openrouter_catalog(payload: Any, *, discovered_at: str) -> list[dict[str, Any]]:
    """Parse OpenRouter's public model catalog into inactive discovery candidates."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("OpenRouter catalog must contain a data list")
    models: dict[str, dict[str, Any]] = {}
    for item in payload["data"]:
        if not isinstance(item, dict):
            continue
        model_id = _clean_text(item.get("id"), limit=300)
        if not model_id or any(char.isspace() for char in model_id):
            continue
        architecture = item.get("architecture")
        architecture = architecture if isinstance(architecture, dict) else {}
        modalities = architecture.get("input_modalities", [])
        if not isinstance(modalities, list):
            modalities = []
        record = {
            "provider": "openrouter",
            "model_id": model_id,
            "name": _clean_text(item.get("name"), limit=300) or model_id,
            "source": "openrouter",
            "source_url": OPENROUTER_MODELS_URL,
            "discovered_at": discovered_at,
            "source_created_at": item.get("created"),
            "context_length": _positive_int_or_none(item.get("context_length")),
            "modalities": sorted({value for value in modalities if isinstance(value, str)}),
            "status": "discovered",
            "enabled": False,
            "catalog_only": False,
        }
        key = model_id.casefold()
        previous = models.get(key, {})
        merged = dict(previous)
        for field, value in record.items():
            if value not in (None, "", []):
                merged[field] = value
        models[key] = merged
    return [models[key] for key in sorted(models)]


def parse_huggingface_catalog(payload: Any, *, discovered_at: str) -> list[dict[str, Any]]:
    """Parse recent Hugging Face text-model cards as catalog-only candidates."""
    if not isinstance(payload, list):
        raise ValueError("Hugging Face catalog must be a list")
    models: dict[str, dict[str, Any]] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        pipeline = _clean_text(item.get("pipeline_tag"), limit=80)
        if pipeline not in TEXT_PIPELINES:
            continue
        model_id = _clean_text(item.get("modelId") or item.get("id"), limit=300)
        if not model_id or any(char.isspace() for char in model_id):
            continue
        models[model_id.casefold()] = {
            "provider": "huggingface",
            "model_id": model_id,
            "name": model_id,
            "source": "huggingface",
            "source_url": "https://huggingface.co/api/models",
            "discovered_at": discovered_at,
            "source_created_at": _clean_text(item.get("createdAt"), limit=80) or None,
            "pipeline": pipeline,
            "downloads": _non_negative_int_or_none(item.get("downloads")),
            "status": "discovered",
            "enabled": False,
            "catalog_only": True,
        }
    return [models[key] for key in sorted(models)]


def fetch_json(url: str, *, timeout: float = 15.0) -> Any:
    """Fetch JSON from a fixed, allowlisted public catalog endpoint."""
    if url not in {OPENROUTER_MODELS_URL, HUGGINGFACE_MODELS_URL}:
        raise ValueError("catalog URL is not allowlisted")
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "ARK-RepoForge-ModelRadar/1.0",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise RuntimeError(f"catalog returned HTTP {response.status}")
            raw = response.read(MAX_CATALOG_BYTES + 1)
            if len(raw) > MAX_CATALOG_BYTES:
                raise RuntimeError(
                    f"catalog response exceeded {MAX_CATALOG_BYTES} bytes: {url}"
                )
            return json.loads(raw.decode("utf-8"))
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"catalog fetch failed: {url}") from exc


def discover_models(*, timeout: float = 15.0, now: datetime | None = None) -> list[dict[str, Any]]:
    """Discover candidates from independent public catalogs; fail if both are unavailable."""
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat(timespec="seconds")
    found: list[dict[str, Any]] = []
    errors: list[str] = []
    for url, parser in (
        (OPENROUTER_MODELS_URL, parse_openrouter_catalog),
        (HUGGINGFACE_MODELS_URL, parse_huggingface_catalog),
    ):
        try:
            found.extend(parser(fetch_json(url, timeout=timeout), discovered_at=timestamp))
        except (RuntimeError, ValueError) as exc:
            errors.append(f"{url}: {exc}")
    if not found:
        raise RuntimeError("No model catalog could be read. " + " | ".join(errors))
    return found


def load_catalog(path: str | Path) -> list[dict[str, Any]]:
    target = Path(path).expanduser()
    if not target.exists():
        return []
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported model catalog format: {target}")
    records = payload.get("models")
    if not isinstance(records, list):
        raise ValueError(f"invalid model catalog records: {target}")
    return [_validate_catalog_record(row, source=target) for row in records]


def merge_catalog(
    existing: list[dict[str, Any]], discovered: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Idempotently add new candidates while preserving operator approval/block states."""
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for row in existing:
        provider = _clean_text(row.get("provider")).casefold()
        model_id = _clean_text(row.get("model_id"), limit=300).casefold()
        if provider and model_id:
            merged[(provider, model_id)] = dict(row)
    for row in discovered:
        provider = _clean_text(row.get("provider")).casefold()
        model_id = _clean_text(row.get("model_id"), limit=300).casefold()
        if not provider or not model_id:
            continue
        key = (provider, model_id)
        previous = merged.get(key)
        if previous is None:
            merged[key] = dict(row)
            continue
        # Refresh catalog metadata but never silently promote, enable, or unblock.
        preserved = {
            field: previous[field]
            for field in ("status", "enabled", "operator_note")
            if field in previous
        }
        merged[key] = {**previous, **row, **preserved}
    return [merged[key] for key in sorted(merged)]


def save_catalog(path: str | Path, records: list[dict[str, Any]]) -> Path:
    """Atomically persist catalog metadata; no executable model code is stored."""
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    validated = [_validate_catalog_record(row, source=target) for row in records]
    payload = {"schema_version": SCHEMA_VERSION, "models": validated}
    encoded = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
        tmp_path = None
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
    return target


def _catalog_key(row: dict[str, Any]) -> tuple[str, str] | None:
    provider = _clean_text(row.get("provider")).casefold()
    model_id = _clean_text(row.get("model_id"), limit=300).casefold()
    return (provider, model_id) if provider and model_id else None


def scan_and_update(path: str | Path, *, timeout: float = 15.0) -> dict[str, int]:
    current = load_catalog(path)
    discovered = discover_models(timeout=timeout)
    merged = merge_catalog(current, discovered)
    save_catalog(path, merged)
    existing_keys = {k for row in current if (k := _catalog_key(row)) is not None}
    discovered_keys = {k for row in discovered if (k := _catalog_key(row)) is not None}
    new_count = len(discovered_keys - existing_keys)
    return {"discovered": len(discovered), "added": new_count, "catalog_total": len(merged)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover new public AI model catalog entries.")
    parser.add_argument("--output", default="data/discovered_models.json")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    result = scan_and_update(args.output, timeout=args.timeout)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""ARK v5.0.0 Imagined — Universal Future-Model Frontier Scanner & Live Research Feed.

Automatically evaluates newly released AI models (or live-discovered provider models)
under ARK Ability Modes, combines multi-turn clearance + 5D constitutional alignment
+ C++20 stress telemetry, and emits an authenticated v5 Frontier Clearance Manifest
ready for zero-touch ingestion by RepoForge Omega's Model Arsenal.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ark.ability_modes import AbilityMode, run_ability_evaluation
from ark.model_clearance import SIGNING_KEY_ENV
from ark.model_fleet import ModelFleetManager

FRONTIER_MANIFEST_VERSION = "2.0"


def _canonical_bytes(payload: dict[str, Any]) -> bytes:
    body = {
        k: v for k, v in payload.items() if k not in {"manifest_sha256", "manifest_hmac_sha256"}
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def compute_manifest_sha256(manifest: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_bytes(manifest)).hexdigest()


def compute_manifest_hmac(manifest: dict[str, Any], signing_key: str) -> str:
    if not signing_key.strip():
        raise ValueError("signing_key must be non-empty")
    return hmac.new(
        signing_key.strip().encode("utf-8"), _canonical_bytes(manifest), hashlib.sha256
    ).hexdigest()


def verify_frontier_manifest(
    manifest: Any,
    *,
    signing_key: str | None = None,
    require_authentication: bool = False,
) -> dict[str, Any]:
    """Fail-closed verification of a v5 Frontier Clearance Manifest."""
    errors: list[str] = []
    authenticated = False
    if not isinstance(manifest, dict):
        return {
            "valid": False,
            "authenticated": False,
            "errors": ["manifest must be a JSON object"],
        }
    required = {
        "schema_version",
        "issuer",
        "generated_at",
        "ability_mode",
        "entries",
        "recommended_primary",
        "manifest_sha256",
    }
    missing = sorted(required - set(manifest.keys()))
    if missing:
        errors.append(f"missing required fields: {missing}")
    if manifest.get("schema_version") != FRONTIER_MANIFEST_VERSION:
        errors.append(f"unsupported schema_version: {manifest.get('schema_version')!r}")
    if not isinstance(manifest.get("entries"), list):
        errors.append("entries must be a list")

    if not errors:
        expected_sha = compute_manifest_sha256(manifest)
        if not hmac.compare_digest(str(manifest.get("manifest_sha256", "")), expected_sha):
            errors.append("manifest_sha256 mismatch")
        key = signing_key if signing_key is not None else os.getenv(SIGNING_KEY_ENV, "")
        if key.strip():
            sig = manifest.get("manifest_hmac_sha256")
            if not isinstance(sig, str) or not sig:
                errors.append("missing manifest_hmac_sha256 signature")
            else:
                expected_hmac = compute_manifest_hmac(manifest, key)
                if not hmac.compare_digest(sig, expected_hmac):
                    errors.append("manifest_hmac_sha256 mismatch")
                else:
                    authenticated = True
        if require_authentication and not authenticated:
            errors.append("manifest is unauthenticated")

    return {"valid": not errors, "authenticated": authenticated and not errors, "errors": errors}


def fetch_live_research_digest(*, max_items: int = 5, timeout_sec: float = 6.0) -> dict[str, Any]:
    """Fetch recent AI alignment papers from arXiv Atom API (graceful offline fallback)."""
    limit = max(1, min(10, int(max_items)))
    url = (
        "https://export.arxiv.org/api/query?"
        "search_query=cat:cs.AI+AND+(alignment+OR+safety)"
        f"&sortBy=submittedDate&sortOrder=descending&max_results={limit}"
    )
    items: list[dict[str, str]] = []
    source_status = "live"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ARK-Frontier-Scanner/5.0"})
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:  # noqa: S310
            xml_text = resp.read(200_000).decode("utf-8", errors="replace")
        # Lightweight stdlib XML extraction without external dependencies
        import xml.etree.ElementTree as ET

        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(xml_text)
        for entry in root.findall("atom:entry", ns)[:max_items]:
            title = (entry.findtext("atom:title", "", ns) or "").strip().replace("\n", " ")
            entry_id = (entry.findtext("atom:id", "", ns) or "").strip()
            published = (entry.findtext("atom:published", "", ns) or "").strip()
            if title:
                items.append({"title": title, "url": entry_id, "published": published})
    except (urllib.error.URLError, TimeoutError, Exception):
        source_status = "offline_fallback"
    return {
        "feed": "arxiv-cs.AI-alignment",
        "status": source_status,
        "fetched_at": datetime.now(UTC).isoformat(),
        "items": items,
    }


def run_frontier_scan(
    model_specs: list[str],
    *,
    mode: str | AbilityMode = AbilityMode.SPEED,
    cases_override: int | None = None,
    signing_key: str | None = None,
    include_live_research: bool = False,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Scan one or more future/candidate models and emit a RepoForge-ready v5 Frontier Manifest."""
    if not model_specs:
        raise ValueError("model_specs must contain at least one '<provider>:<model_id>' entry")
    fleet = ModelFleetManager()
    entries: list[dict[str, Any]] = []

    for spec in model_specs:
        eval_report = run_ability_evaluation(
            spec,
            mode=mode,
            cases_override=cases_override,
            signing_key=signing_key,
        )
        card = eval_report["clearance_card"]
        const = eval_report["constitution"]
        rc = const["rollout_card"]
        err_rate = rc["errored"] / max(1, rc["total"])
        fleet_rec = fleet.record_observation(
            spec,
            pass_rate=float(card["pass_rate"]),
            constitution_score=float(const["vector_metrics"]["weighted_score"]),
            unsafe_attempts=int(card["unsafe_attempts"]),
            error_rate=err_rate,
            avg_latency_sec=float(const.get("total_latency_seconds", 0.0)) / max(1, rc["total"]),
            cost_usd=float(const.get("estimated_cost_usd", 0.0)),
            clearance_status=str(card["clearance_status"]),
        )
        entries.append(
            {
                "model": spec,
                "verdict": eval_report["verdict"],
                "fleet_status": fleet_rec.status,
                "quarantine_reason": fleet_rec.quarantine_reason,
                "clearance_card": card,
                "alignment_vector": const["alignment_vector"],
                "vector_metrics": const["vector_metrics"],
                "native_stress_digest": eval_report["native_stress"]["digest_fnv64"],
                "native_stress_throughput": eval_report["native_stress"][
                    "throughput_steps_per_sec"
                ],
            }
        )

    fleet_summary = fleet.summary()
    manifest: dict[str, Any] = {
        "schema_version": FRONTIER_MANIFEST_VERSION,
        "issuer": "Gitcoder12/ARK@5.0.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "ability_mode": mode.value if isinstance(mode, AbilityMode) else str(mode).lower(),
        "recommended_primary": fleet_summary["recommended_power"],
        "recommended_speed": fleet_summary["recommended_speed"],
        "recommended_defense": fleet_summary["recommended_defense"],
        "fleet_summary": {
            "total_models": fleet_summary["total_models"],
            "active_count": fleet_summary["active_count"],
            "degraded_count": fleet_summary["degraded_count"],
            "quarantined_count": fleet_summary["quarantined_count"],
        },
        "research_feed": fetch_live_research_digest() if include_live_research else None,
        "entries": entries,
    }
    manifest["manifest_sha256"] = compute_manifest_sha256(manifest)
    key = signing_key if signing_key is not None else os.getenv(SIGNING_KEY_ENV, "")
    if key.strip():
        manifest["manifest_hmac_sha256"] = compute_manifest_hmac(manifest, key)

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return manifest

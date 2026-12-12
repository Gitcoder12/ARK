"""ARK-side validation for RepoForge result envelopes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

CONTRACT_VERSION = "1.0"


def read_repoforge_result(result: Mapping[str, Any], *, request_id: str) -> tuple[dict[str, Any], ...]:
    """Validate a RepoForge response and return normalized finding records."""
    if not isinstance(result, Mapping):
        raise TypeError("result must be a mapping")
    if result.get("contract") != "ark-repoforge":
        raise ValueError("unsupported integration contract")
    if result.get("contract_version") != CONTRACT_VERSION:
        raise ValueError("unsupported integration contract version")
    if result.get("producer") != "repoforge" or result.get("consumer") != "ark":
        raise ValueError("invalid result producer/consumer identity")
    if result.get("request_id") != request_id:
        raise ValueError("result request_id does not match the submitted campaign")
    if result.get("execution") != "fixture_evaluation_only":
        raise ValueError("unsupported result execution state")
    findings = result.get("findings")
    if not isinstance(findings, list):
        raise ValueError("findings must be a list")

    normalized: list[dict[str, Any]] = []
    for finding in findings:
        if not isinstance(finding, Mapping):
            raise ValueError("each finding must be an object")
        if finding.get("status") not in {"finding", "clear"}:
            raise ValueError("finding status must be finding or clear")
        count = finding.get("evidence_count")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("evidence_count must be a non-negative integer")
        if not isinstance(finding.get("mode_id"), str) or not isinstance(
            finding.get("summary"), str
        ):
            raise ValueError("finding mode_id and summary must be strings")
        normalized.append(dict(finding))
    return tuple(normalized)

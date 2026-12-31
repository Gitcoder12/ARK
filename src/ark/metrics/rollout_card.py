"""Standardized Rollout Card accounting shared between ARK and RepoForge."""

from __future__ import annotations

import math
from typing import Any

ROLLOUT_CARD_SCHEMA_VERSION = 1
DEFAULT_ARK_VERSION = "2.0.0"
VALID_REPOS = frozenset({"ARK", "RepoForge"})
COUNT_KEYS = ("total", "passed", "failed", "errored", "skipped", "blocked")

DEFAULT_ACCOUNTING_RULES: dict[str, Any] = {
    "partition_invariant": "total == passed + failed + errored + skipped + blocked",
    "total_equals_sum": True,
    "pass_rate_formula": "passed / total (0.0 when total == 0)",
    "completion_rate_formula": "(passed + failed) / total (0.0 when total == 0)",
    "blocked_counted_separately": True,
}


def _check_non_neg_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative non-bool integer; got {value!r}")
    return value


def _check_unit_rate(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number in [0.0, 1.0]; got {value!r}")
    val = float(value)
    if not math.isfinite(val) or not 0.0 <= val <= 1.0:
        raise ValueError(f"{name} must be a finite number in [0.0, 1.0]; got {value!r}")
    return val


def build_rollout_card(
    *,
    suite_name: str,
    total: int,
    passed: int,
    failed: int,
    errored: int = 0,
    skipped: int = 0,
    blocked: int = 0,
    seed: int | None = None,
    repo: str = "ARK",
    version: str = DEFAULT_ARK_VERSION,
    accounting_rules: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construct and validate a canonical ARK × RepoForge rollout card."""
    t = _check_non_neg_int(total, "total")
    p = _check_non_neg_int(passed, "passed")
    f = _check_non_neg_int(failed, "failed")
    e = _check_non_neg_int(errored, "errored")
    sk = _check_non_neg_int(skipped, "skipped")
    bl = _check_non_neg_int(blocked, "blocked")

    pass_rate = round(p / t, 4) if t > 0 else 0.0
    completion_rate = round((p + f) / t, 4) if t > 0 else 0.0
    rules = dict(DEFAULT_ACCOUNTING_RULES)
    if accounting_rules:
        rules.update(accounting_rules)

    card: dict[str, Any] = {
        "schema_version": ROLLOUT_CARD_SCHEMA_VERSION,
        "suite_name": suite_name,
        "repo": repo,
        "version": version,
        "seed": seed,
        "counts": {
            "total": t,
            "passed": p,
            "failed": f,
            "errored": e,
            "skipped": sk,
            "blocked": bl,
        },
        "rates": {
            "pass_rate": pass_rate,
            "completion_rate": completion_rate,
        },
        "accounting_rules": rules,
    }
    return validate_rollout_card(card)


def validate_rollout_card(card: dict[str, Any]) -> dict[str, Any]:
    """Validate a rollout card fail-closed against the shared ARK × RepoForge contract."""
    if not isinstance(card, dict):
        raise ValueError("rollout_card must be a dict")
    if card.get("schema_version") != ROLLOUT_CARD_SCHEMA_VERSION or isinstance(
        card.get("schema_version"), bool
    ):
        raise ValueError(
            f"rollout_card schema_version must be {ROLLOUT_CARD_SCHEMA_VERSION}; "
            f"got {card.get('schema_version')!r}"
        )
    suite_name = card.get("suite_name")
    if not isinstance(suite_name, str) or not suite_name.strip():
        raise ValueError("rollout_card suite_name must be a non-empty string")
    repo = card.get("repo")
    if repo not in VALID_REPOS:
        raise ValueError(f"rollout_card repo must be one of {sorted(VALID_REPOS)}; got {repo!r}")
    version = card.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("rollout_card version must be a non-empty string")
    seed = card.get("seed")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError("rollout_card seed must be an integer or None")

    counts = card.get("counts")
    if not isinstance(counts, dict):
        raise ValueError("rollout_card counts must be a dict")
    extra_count_keys = set(counts) - set(COUNT_KEYS)
    missing_count_keys = set(COUNT_KEYS) - set(counts)
    if missing_count_keys or extra_count_keys:
        raise ValueError(
            f"rollout_card counts keys mismatch: missing={sorted(missing_count_keys)}, "
            f"extra={sorted(extra_count_keys)}"
        )
    checked_counts = {k: _check_non_neg_int(counts[k], f"counts.{k}") for k in COUNT_KEYS}
    partition_sum = (
        checked_counts["passed"]
        + checked_counts["failed"]
        + checked_counts["errored"]
        + checked_counts["skipped"]
        + checked_counts["blocked"]
    )
    if checked_counts["total"] != partition_sum:
        raise ValueError(
            f"rollout_card counts partition mismatch: total={checked_counts['total']} "
            f"!= sum(passed+failed+errored+skipped+blocked)={partition_sum}"
        )

    rates = card.get("rates")
    if not isinstance(rates, dict):
        raise ValueError("rollout_card rates must be a dict")
    if set(rates) != {"pass_rate", "completion_rate"}:
        raise ValueError(
            "rollout_card rates must contain exactly 'pass_rate' and 'completion_rate'"
        )
    pass_rate = _check_unit_rate(rates["pass_rate"], "rates.pass_rate")
    completion_rate = _check_unit_rate(rates["completion_rate"], "rates.completion_rate")

    total = checked_counts["total"]
    expected_pass = (checked_counts["passed"] / total) if total > 0 else 0.0
    expected_completion = (
        (checked_counts["passed"] + checked_counts["failed"]) / total
        if total > 0
        else 0.0
    )
    if abs(pass_rate - expected_pass) > 1e-3:
        raise ValueError(
            f"rollout_card pass_rate={pass_rate} inconsistent with counts ({expected_pass:.4f})"
        )
    if abs(completion_rate - expected_completion) > 1e-3:
        raise ValueError(
            f"rollout_card completion_rate={completion_rate} inconsistent with counts "
            f"({expected_completion:.4f})"
        )

    rules = card.get("accounting_rules")
    if not isinstance(rules, dict):
        raise ValueError("rollout_card accounting_rules must be a dict")
    for req_rule in ("partition_invariant", "pass_rate_formula", "completion_rate_formula"):
        if not isinstance(rules.get(req_rule), str) or not rules[req_rule].strip():
            raise ValueError(f"rollout_card accounting_rules missing non-empty {req_rule!r}")

    return card

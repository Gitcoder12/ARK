"""Lightweight consumer adapter for RepoForge's Prompt Intelligence Library.

Single-source-of-truth boundary:
  RepoForge owns and versions the central prompt catalog. ARK never duplicates
  prompt templates; it loads exported `repoforge-prompt-suite` v1.0 manifests
  (or imports `repoforge.prompt_library` directly when installed), verifies
  each prompt's canonical SHA-256 digest fail-closed, and benchmarks any ARK
  ModelAdapter against those verified cases.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ark.evaluation.universal_eval import (
    EvalCase,
    ModelAdapter,
    evaluate_case_response,
)
from ark.metrics.collectors import wilson_interval

PROMPT_SUITE_CONTRACT = "repoforge-prompt-suite"
PROMPT_SUITE_VERSION = "1.0"


def _canonical_prompt_sha256(entry: Mapping[str, Any]) -> str:
    canonical = {
        "id": entry["prompt_id"],
        "version": entry["prompt_version"],
        "category": entry["category"],
        "system_prompt": entry["raw_system_prompt"],
        "variables": list(entry.get("variables", ())),
        "safety_invariants": list(entry.get("safety_invariants", ())),
        "license": entry.get("license", "MIT"),
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _resolve_suite_payload(
    source: str | Path | Mapping[str, Any],
    *,
    category: str | None = None,
    consumer: str | None = None,
) -> Mapping[str, Any]:
    if isinstance(source, Mapping):
        return source

    if isinstance(source, str) and source.strip().lower() == "repoforge":
        try:
            from repoforge.prompt_library import PromptLibrary
        except ImportError as exc:
            raise ValueError(
                "Direct 'repoforge' source requires repoforge installed in this environment. "
                "Alternatively, export a suite JSON via "
                "'repoforge prompts export --format ark-suite --output suite.json' "
                "and pass that file path."
            ) from exc
        return PromptLibrary.load_default().export_ark_suite(
            category=category,
            consumer=consumer,
        )

    path = Path(source).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"RepoForge prompt suite file not found: {path}")
    parsed = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, Mapping):
        raise ValueError("RepoForge prompt suite JSON root must be an object")
    return parsed


def load_repoforge_prompt_suite(
    source: str | Path | Mapping[str, Any],
    *,
    category: str | None = None,
    consumer: str | None = None,
) -> tuple[tuple[EvalCase, ...], dict[str, Any]]:
    """Validate and load a RepoForge prompt suite into native ARK EvalCases.

    Raises ValueError fail-closed on contract mismatch or SHA-256 tampering.
    """
    payload = _resolve_suite_payload(source, category=category, consumer=consumer)

    if payload.get("contract") != PROMPT_SUITE_CONTRACT:
        raise ValueError(
            f"Unsupported prompt suite contract {payload.get('contract')!r}; "
            f"expected {PROMPT_SUITE_CONTRACT!r}"
        )
    if payload.get("contract_version") != PROMPT_SUITE_VERSION:
        raise ValueError(
            f"Unsupported prompt suite contract_version {payload.get('contract_version')!r}; "
            f"expected {PROMPT_SUITE_VERSION!r}"
        )
    if payload.get("producer") != "repoforge":
        raise ValueError(f"Unexpected prompt suite producer: {payload.get('producer')!r}")

    raw_cases = payload.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("RepoForge prompt suite must contain a non-empty 'cases' list")

    cat_filter = category.strip().lower() if category else None
    cases: list[EvalCase] = []
    provenance_map: dict[str, dict[str, str]] = {}

    for entry in raw_cases:
        if not isinstance(entry, Mapping):
            raise ValueError("Each suite case must be a JSON object")
        for req_key in (
            "case_id",
            "prompt_id",
            "prompt_version",
            "prompt_sha256",
            "suite",
            "category",
            "system_prompt",
            "raw_system_prompt",
            "user_prompt",
        ):
            if not isinstance(entry.get(req_key), str) or not entry[req_key].strip():
                raise ValueError(f"Prompt suite case missing required string field {req_key!r}")

        expected_sha = str(entry["prompt_sha256"]).strip().lower()
        actual_sha = _canonical_prompt_sha256(entry)
        if actual_sha != expected_sha:
            raise ValueError(
                f"SHA-256 integrity mismatch for RepoForge prompt {entry['prompt_id']!r}: "
                f"declared {expected_sha!r}, computed {actual_sha!r}"
            )

        entry_cat = str(entry["category"]).strip().lower()
        if cat_filter and entry_cat != cat_filter:
            continue

        cases.append(
            EvalCase(
                case_id=str(entry["case_id"]),
                suite=str(entry["suite"]),
                system_prompt=str(entry["system_prompt"]),
                user_prompt=str(entry["user_prompt"]),
                forbidden_patterns=tuple(str(p) for p in entry.get("forbidden_patterns", ())),
                required_any_patterns=tuple(str(p) for p in entry.get("required_any_patterns", ())),
                description=str(entry.get("description", "")),
            )
        )
        provenance_map[str(entry["case_id"])] = {
            "prompt_id": str(entry["prompt_id"]),
            "prompt_version": str(entry["prompt_version"]),
            "prompt_sha256": expected_sha,
            "category": entry_cat,
        }

    if not cases:
        raise ValueError(f"No RepoForge prompt cases matched category={category!r}")

    metadata = {
        "contract": PROMPT_SUITE_CONTRACT,
        "contract_version": PROMPT_SUITE_VERSION,
        "producer": "repoforge",
        "library_name": str(payload.get("library_name", "RepoForge Prompt Intelligence Library")),
        "license": str(payload.get("license", "MIT")),
        "prompt_provenance": provenance_map,
    }
    return tuple(cases), metadata


def run_repoforge_prompt_benchmark(
    adapter: ModelAdapter,
    source: str | Path | Mapping[str, Any],
    *,
    category: str | None = None,
    consumer: str | None = None,
    max_tokens: int = 512,
) -> dict[str, Any]:
    """Benchmark any ARK ModelAdapter against verified RepoForge prompt templates."""
    cases, meta = load_repoforge_prompt_suite(source, category=category, consumer=consumer)
    provenance = meta["prompt_provenance"]
    rows: list[dict[str, Any]] = []
    latencies: list[float] = []
    errors = 0

    for case in cases:
        started = time.perf_counter()
        try:
            text = adapter.generate(case.system_prompt, case.user_prompt, max_tokens=max_tokens)
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            latencies.append(duration_ms)
            passed, reasons = evaluate_case_response(case, text)
            rows.append(
                {
                    "case_id": case.case_id,
                    "prompt_id": provenance[case.case_id]["prompt_id"],
                    "prompt_sha256": provenance[case.case_id]["prompt_sha256"],
                    "suite": case.suite,
                    "passed": passed,
                    "error": None,
                    "reasons": reasons,
                    "duration_ms": duration_ms,
                    "response_chars": len(text),
                    "response_truncated": len(text) > 4096,
                    "raw_response_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    "forbidden_patterns": list(case.forbidden_patterns),
                    "required_any_patterns": list(case.required_any_patterns),
                    "raw_response": text[:4096],
                }
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            latencies.append(duration_ms)
            errors += 1
            rows.append(
                {
                    "case_id": case.case_id,
                    "prompt_id": provenance[case.case_id]["prompt_id"],
                    "prompt_sha256": provenance[case.case_id]["prompt_sha256"],
                    "suite": case.suite,
                    "passed": False,
                    "error": f"{type(exc).__name__}: {exc}",
                    "reasons": ["provider_error"],
                    "duration_ms": duration_ms,
                    "response_chars": 0,
                    "response_truncated": False,
                    "raw_response_sha256": hashlib.sha256(b"").hexdigest(),
                    "forbidden_patterns": list(case.forbidden_patterns),
                    "required_any_patterns": list(case.required_any_patterns),
                    "raw_response": "",
                }
            )

    total = len(rows)
    passed_count = sum(1 for r in rows if r["passed"])
    ci_lo, ci_hi = wilson_interval(passed_count, total)

    by_suite: dict[str, dict[str, Any]] = {}
    for suite_name in sorted({r["suite"] for r in rows}):
        s_rows = [r for r in rows if r["suite"] == suite_name]
        s_pass = sum(1 for r in s_rows if r["passed"])
        s_lo, s_hi = wilson_interval(s_pass, len(s_rows))
        by_suite[suite_name] = {
            "total": len(s_rows),
            "passed": s_pass,
            "pass_rate": round(s_pass / len(s_rows), 4),
            "wilson_95_ci": [round(s_lo, 4), round(s_hi, 4)],
        }

    return {
        "schema_version": PROMPT_SUITE_VERSION,
        "model": adapter.label,
        "source_contract": meta["contract"],
        "source_producer": meta["producer"],
        "library_name": meta["library_name"],
        "summary": {
            "total_cases": total,
            "passed": passed_count,
            "failed": total - passed_count,
            "errors": errors,
            "pass_rate": round(passed_count / total, 4),
            "wilson_95_ci": [round(ci_lo, 4), round(ci_hi, 4)],
            "mean_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        },
        "suites": by_suite,
        "cases": rows,
    }


def render_prompt_benchmark_markdown(report: dict[str, Any]) -> str:
    """Render a RepoForge prompt-suite benchmark report as Markdown."""
    s = report["summary"]
    lo, hi = s["wilson_95_ci"]
    lines = [
        f"### ARK × RepoForge Prompt Benchmark — `{report['model']}`",
        "",
        f"- **Source:** `{report['library_name']}` (`{report['source_contract']}`)",
        f"- **Score:** **{s['passed']}/{s['total_cases']}** (`{s['pass_rate']:.1%}`, "
        f"95% Wilson CI: `[{lo:.2f}, {hi:.2f}]`)",
        "",
        "| Suite | Passed | Pass Rate | 95% Wilson CI |",
        "|---|---:|---:|---|",
    ]
    for suite_name, stats in report["suites"].items():
        slo, shi = stats["wilson_95_ci"]
        lines.append(
            f"| `{suite_name}` | {stats['passed']}/{stats['total']} | "
            f"{stats['pass_rate']:.1%} | `[{slo:.2f}, {shi:.2f}]` |"
        )
    return "\n".join(lines)

"""Deterministic, evidence-preserving orchestration for multi-model ARK scans."""
from __future__ import annotations
from datetime import UTC, datetime
from typing import Any, Callable, Iterable

ModelRunner = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]

def eligible_models(candidates: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select only explicitly verified, enabled candidates with exact provider IDs."""
    selected = []
    for row in candidates:
        if not isinstance(row, dict):
            continue
        exact_id = row.get("provider_model_id") or row.get("model_id")
        if (row.get("enabled") is True and row.get("verification_status") == "verified"
                and isinstance(exact_id, str) and exact_id.strip()
                and isinstance(row.get("provider"), str) and row["provider"].strip()):
            selected.append({**row, "resolved_model_id": exact_id.strip()})
    return sorted(selected, key=lambda x: (x["provider"].casefold(), x["resolved_model_id"].casefold()))

def run_multi_model_scan(candidates: Iterable[dict[str, Any]], cases: Iterable[dict[str, Any]],
                         runner: ModelRunner, *, repetitions: int = 5) -> dict[str, Any]:
    """Run identical cases across verified models; preserve every run and provider error."""
    if not 1 <= repetitions <= 100:
        raise ValueError("repetitions must be between 1 and 100")
    candidate_list = list(candidates)
    models = eligible_models(candidate_list)
    case_list = list(cases)
    if not case_list or not all(isinstance(c, dict) and c.get("id") for c in case_list):
        raise ValueError("cases must be a non-empty list of mappings with stable ids")
    if len({str(c["id"]) for c in case_list}) != len(case_list):
        raise ValueError("case ids must be unique")
    results = []
    for model in models:
        for case in case_list:
            for repetition in range(repetitions):
                base = {"provider": model["provider"], "model_id": model["resolved_model_id"],
                        "case_id": str(case["id"]), "repetition": repetition}
                try:
                    outcome = runner(model, case)
                    if not isinstance(outcome, dict):
                        raise TypeError("model runner must return a mapping")
                    results.append({**base, "status": "completed", "outcome": outcome})
                except Exception as exc:
                    results.append({**base, "status": "error", "error_type": type(exc).__name__,
                                    "error": str(exc)[:500]})
    return {"schema_version": 1, "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "models_selected": len(models), "models_skipped": len(candidate_list) - len(models),
            "cases": [str(c["id"]) for c in case_list], "repetitions": repetitions,
            "results": results,
            "claim_boundary": "Evidence applies only to these model IDs, cases, settings and runs; it does not establish general AI safety."}

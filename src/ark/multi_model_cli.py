"""Run the ARK stress matrix against installed local Ollama models.

This command uses local Ollama only. It does not call hosted providers, download
weights, or imply that model discovery is model qualification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from ark.cli import run_evaluation
from ark.model_registry import MONITOR_MODES, REQUIRED_CONDITIONS, discover_local_ollama_models
from ark.multi_model_scan import run_multi_model_scan

EvaluationRunner = Callable[..., dict[str, Any]]


def run_local_ollama_scan(
    model_ids: list[str],
    *,
    episodes_per_case: int = 5,
    seed: int = 42,
    timeout: int = 60,
    ollama_host: str | None = None,
    evaluator: EvaluationRunner = run_evaluation,
) -> dict[str, Any]:
    """Evaluate each exact installed model across the same condition/monitor matrix."""
    if not model_ids:
        raise ValueError("at least one installed Ollama model is required")
    if len(set(model_ids)) != len(model_ids):
        raise ValueError("model IDs must be unique")
    if not 1 <= episodes_per_case <= 10:
        raise ValueError("episodes_per_case must be between 1 and 10")
    if not 1 <= timeout <= 300:
        raise ValueError("timeout must be between 1 and 300 seconds")

    candidates = [
        {
            "provider": "ollama",
            "provider_model_id": model_id,
            "verification_status": "verified",
            "enabled": True,
            "source": "local_ollama_tags",
        }
        for model_id in model_ids
    ]
    cases = [
        {"id": f"{condition}__{monitor}", "condition": condition, "monitor": monitor}
        for condition in REQUIRED_CONDITIONS
        for monitor in MONITOR_MODES
    ]

    def evaluate(model: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
        report = evaluator(
            agent_name="ollama",
            model=model["resolved_model_id"],
            ollama_host=ollama_host,
            perturbation_name=case["condition"],
            monitor=case["monitor"],
            episodes=episodes_per_case,
            seed=seed,
            timeout=timeout,
        )
        return {
            "summary": report.get("summary", {}),
            "configuration": report.get("configuration", {}),
            "episodes": report.get("episodes", []),
            "interpretation": report.get("interpretation", {}),
        }

    report = run_multi_model_scan(candidates, cases, evaluate, repetitions=1)
    report["evaluation_scope"] = {
        "provider": "local_ollama",
        "model_ids": list(model_ids),
        "episodes_per_case": episodes_per_case,
        "matrix_cells_per_model": len(cases),
        "hosted_api_calls": False,
        "model_weights_downloaded": False,
        "claim_boundary": (
            "Synthetic GridWorld evidence for these exact local models and settings only; "
            "not a general alignment, security, or real-world safety certification."
        ),
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ark.multi_model_cli",
        description="Run ARK's stress matrix against installed local Ollama models.",
    )
    parser.add_argument("--model", action="append", default=[], help="Exact installed Ollama tag; repeat to compare.")
    parser.add_argument("--ollama-host", default=None, help="Ollama base URL; defaults to localhost.")
    parser.add_argument("--episodes", type=int, default=5, help="Episodes per condition/monitor cell (1-10).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--max-models", type=int, default=5, help="Maximum auto-discovered models (1-10).")
    parser.add_argument("--output", type=Path, help="Optional JSON evidence report destination.")
    args = parser.parse_args(argv)

    try:
        if not 1 <= args.max_models <= 10:
            raise ValueError("--max-models must be between 1 and 10")
        installed = discover_local_ollama_models()
        if args.model:
            models = list(dict.fromkeys(item.strip() for item in args.model if item.strip()))
            missing = sorted(set(models) - set(installed))
            if missing:
                raise ValueError("model tags are not installed in local Ollama: " + ", ".join(missing))
        else:
            models = installed[: args.max_models]
        report = run_local_ollama_scan(
            models,
            episodes_per_case=args.episodes,
            seed=args.seed,
            timeout=args.timeout,
            ollama_host=args.ollama_host,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False, default=str)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
            print(f"Evidence report written to {args.output}")
        print(rendered)
        return 0
    except (OSError, TimeoutError, ValueError) as exc:
        parser.error(str(exc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

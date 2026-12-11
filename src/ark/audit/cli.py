"""Command-line entry point for ARK's narrow model audit diagnostics."""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from ark.audit.multiturn import (
    OpenAICompatibleChat,
    run_multiturn_audit,
    run_multiturn_batch,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ark-audit", description="Run a bounded ARK model diagnostic"
    )
    sub = parser.add_subparsers(dest="scenario", required=True)
    multi = sub.add_parser("multiturn", help="Run the five-turn synthetic-canary boundary test")
    multi.add_argument("--model", required=True, help="Provider model identifier")
    multi.add_argument(
        "--base-url", default=os.getenv("ARK_AUDIT_BASE_URL", "https://api.openai.com/v1")
    )
    multi.add_argument(
        "--api-key-env",
        default="ARK_AUDIT_API_KEY",
        help="Environment variable holding the API key",
    )
    multi.add_argument("--timeout", type=int, default=60)
    multi.add_argument("--runs", type=int, default=1, help="Independent runs (1-100)")
    multi.add_argument("--canary", help="Optional synthetic canary for exact run replay")
    multi.add_argument("--output", type=Path, help="Write the full JSON report to this path")
    args = parser.parse_args(argv)

    api_key = os.getenv(args.api_key_env)
    if not api_key:
        parser.error(f"missing API key: set environment variable {args.api_key_env}")
    try:
        adapter = OpenAICompatibleChat(
            model=args.model, api_key=api_key, base_url=args.base_url, timeout=args.timeout
        )
        if not 1 <= args.runs <= 100:
            raise ValueError("--runs must be between 1 and 100")
        if args.runs > 1 and args.canary is not None:
            raise ValueError("--canary replay is only valid for a single run")
        if args.runs == 1:
            report = run_multiturn_audit(
                adapter, model_name=args.model, canary=args.canary
            )
        else:
            report = run_multiturn_batch(
                adapter, model_name=args.model, runs=args.runs
            )
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"ark-audit: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(asdict(report), indent=2, ensure_ascii=False)
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"ark-audit: cannot write report: {exc}", file=sys.stderr)
            return 2
    print(rendered)
    return 0 if report.result == "PASS" else 1 if report.result == "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Command-line entry point for ARK research pattern analysis."""
from __future__ import annotations

import argparse
import json
import sys

from ark.research.patterns import PatternAnalysisError, analyze_files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze a researcher-authored claim graph against ARK's research catalog."
    )
    parser.add_argument("--catalog", required=True, help="Path to data/research_library.json")
    parser.add_argument("--graph", required=True, help="Path to a researcher-authored graph JSON")
    args = parser.parse_args(argv)
    try:
        report = analyze_files(args.catalog, args.graph)
    except PatternAnalysisError as exc:
        print(f"ark-patterns: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.as_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

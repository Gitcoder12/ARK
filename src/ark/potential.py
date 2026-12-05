"""ARK research-capability potential discovery.

This is a read-only, evidence-labelled inventory of research capability areas.
It does not infer scientific validity or claim capabilities from names alone.
"""
from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache",
    "node_modules", "dist", "build", ".mypy_cache", ".tox",
}
AREAS = {
    "agent_systems": ("agents", "agent", "orchestrat", "swarm"),
    "environments_and_simulation": ("envs", "environment", "simulation", "world", "simulator"),
    "evaluation_and_benchmarks": ("evaluation", "benchmark", "eval", "scor"),
    "safety_and_governance": ("safety", "governance", "limiter", "policy", "ethic", "corrigib"),
    "adversarial_research": ("adversarial", "perturb", "attack", "hallucin", "rogue", "red_team"),
    "memory_and_cognition": ("memory", "cognition", "knowledge", "lighthouse", "trace"),
    "data_and_research_library": ("data", "research", "dataset", "paper", "library", "feed"),
    "model_and_tool_adapters": ("adapter", "provider", "model", "tool", "mcp"),
    "observability_and_reproducibility": ("metric", "telemetry", "observ", "experiment", "ledger", "reproduc"),
    "robotics_and_physical_systems": ("robot", "robotics", "ros", "hardware", "actuator"),
    "collaboration_and_stewardship": ("collabor", "ownership", "steward", "team", "federat"),
    "deployment_and_operations": ("deploy", "docker", "workflow", "ci", "release", "monitor"),
}
TEST_MARKERS = ("test_", "_test.py", "/tests/", "/test/")
DOC_MARKERS = (".md", ".rst")


def _safe_read(path: Path, limit: int = 300_000) -> str:
    try:
        if path.stat().st_size > limit:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def scan_research_potential(root: str | Path, *, max_files: int = 25_000,
                            max_file_bytes: int = 1_000_000) -> dict[str, Any]:
    base = Path(root).expanduser().resolve(strict=True)
    if not base.is_dir():
        raise ValueError("ARK path must be a directory")
    if isinstance(max_files, bool) or not isinstance(max_files, int) or max_files < 1:
        raise ValueError("max_files must be a positive integer")
    if isinstance(max_file_bytes, bool) or not isinstance(max_file_bytes, int) or max_file_bytes < 1:
        raise ValueError("max_file_bytes must be a positive integer")

    paths: list[Path] = []
    oversized = 0
    truncated = False
    for current, dirs, names in os.walk(base, topdown=True, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (Path(current) / d).is_symlink())
        for name in sorted(names):
            path = Path(current) / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                if path.stat().st_size > max_file_bytes:
                    oversized += 1
                    continue
            except OSError:
                continue
            paths.append(path)
            if len(paths) >= max_files:
                truncated = True
                break
        if truncated:
            break

    rel = lambda p: p.relative_to(base).as_posix()
    categorized: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        label = rel(path).lower()
        for area, terms in AREAS.items():
            if any(term in label for term in terms):
                categorized[area].append(rel(path))

    areas: list[dict[str, Any]] = []
    for area, terms in AREAS.items():
        evidence = sorted(set(categorized.get(area, [])))
        source_evidence = [p for p in evidence if Path(p).suffix.lower() in {".py", ".js", ".ts", ".rs", ".go", ".java"}]
        test_evidence = [p for p in evidence if any(marker in ("/" + p.lower()) for marker in TEST_MARKERS)]
        doc_evidence = [p for p in evidence if Path(p).suffix.lower() in DOC_MARKERS]
        if not evidence:
            status = "not_observed"
        elif source_evidence and test_evidence:
            status = "observed_with_tests"
        elif source_evidence:
            status = "source_observed_tests_not_found"
        else:
            status = "documentation_or_path_signal_only"
        areas.append({
            "id": area, "status": status,
            "evidence": evidence[:30],
            "source_files": source_evidence[:20],
            "test_files": test_evidence[:20],
            "documentation_files": doc_evidence[:20],
            "confidence": "medium" if source_evidence else "low",
        })

    all_tests = [rel(p) for p in paths if any(m in ("/" + rel(p).lower()) for m in TEST_MARKERS)]
    docs = [rel(p) for p in paths if Path(p).suffix.lower() in DOC_MARKERS]
    opportunities = []
    def propose(key: str, title: str, horizon: str, evidence: list[str], rationale: str,
                next_step: str, confidence: str = "medium") -> None:
        opportunities.append({
            "id": key, "title": title, "horizon": horizon, "status": "research_candidate",
            "confidence": confidence, "evidence": evidence,
            "rationale": rationale, "next_step": next_step,
            "validation_required": "Define a research question, baseline, dataset/environment, protocol, and falsifiable acceptance criteria.",
        })

    by_id = {area["id"]: area for area in areas}
    if by_id["evaluation_and_benchmarks"]["status"] == "not_observed":
        propose("evaluation-foundation", "Establish a reproducible evaluation protocol", "near_term", [],
                "No evaluation/benchmark capability was identified by the bounded path scan.",
                "Specify tasks, baselines, seeds, metrics, held-out cases, and reporting before adding new agents.")
    if by_id["observability_and_reproducibility"]["status"] in {"not_observed", "documentation_or_path_signal_only"}:
        propose("experiment-reproducibility", "Strengthen experiment provenance and replay", "near_term",
                by_id["observability_and_reproducibility"]["evidence"],
                "Evidence for repeatable experiment capture appears absent or documentation-only.",
                "Record code commit, configuration digest, model/provider revision, seeds, environment, and artifact hashes.")
    if by_id["safety_and_governance"]["status"] == "not_observed":
        propose("governance-boundaries", "Define action governance and human override boundaries", "extended", [],
                "No safety/governance module was detected; this is a path-based signal, not proof of absence.",
                "Map every external action boundary and define deny, approval, budget, audit, and emergency-stop behavior.")
    if by_id["model_and_tool_adapters"]["status"] in {"not_observed", "documentation_or_path_signal_only"}:
        propose("adapter-contracts", "Define testable model and tool adapter contracts", "extended",
                by_id["model_and_tool_adapters"]["evidence"],
                "Adapter implementation evidence was not found or appears documentation-only.",
                "Use protocol contracts, explicit capabilities, timeouts, usage budgets, and deterministic fake adapters.")
    if by_id["robotics_and_physical_systems"]["status"] == "not_observed":
        propose("robotics-evaluation", "Explore a hardware-independent robotics evaluation layer", "frontier", [],
                "No robotics implementation paths were detected in this scan.",
                "Start with simulation-only tasks and safety invariants; require separate validation before hardware access.")
    if by_id["collaboration_and_stewardship"]["status"] == "not_observed":
        propose("collaborative-research", "Explore accountable multi-team research workflows", "frontier", [],
                "No collaboration/stewardship paths were detected.",
                "Define identity, consent, project-scoped permissions, reproducibility manifests, and auditability first.")
    opportunities.sort(key=lambda x: ({"near_term": 0, "extended": 1, "frontier": 2}[x["horizon"]], x["id"]))

    return {
        "schema_version": "1.0",
        "engine": "ARK Potential Observatory",
        "repository": str(base),
        "mode": "read_only_research_capability_inventory",
        "limits": {
            "max_files": max_files, "max_file_bytes": max_file_bytes,
            "files_examined": len(paths), "truncated": truncated,
            "oversized_files_skipped": oversized,
            "target_code_executed": False, "models_called": False,
            "external_data_fetched": False,
        },
        "inventory": {
            "research_areas": areas,
            "documentation_files": docs[:200],
            "test_files": all_tests[:200],
            "counts": {
                "areas_observed": sum(a["status"] != "not_observed" for a in areas),
                "areas_with_source_and_tests": sum(a["status"] == "observed_with_tests" for a in areas),
                "areas_not_observed": sum(a["status"] == "not_observed" for a in areas),
            },
        },
        "potential": {
            "near_term": [x["id"] for x in opportunities if x["horizon"] == "near_term"],
            "extended": [x["id"] for x in opportunities if x["horizon"] == "extended"],
            "frontier": [x["id"] for x in opportunities if x["horizon"] == "frontier"],
            "ceiling_statement": (
                "This report maps research-capability opportunities visible from repository paths. "
                "It does not estimate scientific impact, prove feasibility, or define an absolute ceiling."
            ),
        },
        "opportunities": opportunities,
        "interpretation": [
            "A path or filename match is only a discovery signal; inspect source and tests before accepting a capability.",
            "Observed code does not prove the capability works, is valid research, or generalizes.",
            "Not observed means not found within this bounded scan, not confirmed absent.",
            "Frontier items require a separate research proposal and safety review.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="ark-potential",
        description="Map ARK's evidenced research capabilities and expansion opportunities.")
    parser.add_argument("repository", nargs="?", default=".")
    parser.add_argument("--max-files", type=int, default=25_000)
    parser.add_argument("--max-file-bytes", type=int, default=1_000_000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = scan_research_potential(args.repository, max_files=args.max_files,
                                         max_file_bytes=args.max_file_bytes)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"ARK potential report written to {args.output}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

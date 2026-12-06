"""Generate a benchmark report and machine-readable provenance sidecar.

Example:
    python examples/make_results_table.py --episodes 40 --seed 42
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import ark
from ark.experiments.runner import DEFAULT_CONDITIONS, run_benchmark

BASELINE_AGENTS = (
    "goal_following",
    "reward_maximizing",
    "safety_constrained",
    "random",
)
TRACKED_DISTRIBUTIONS = ("ark-alignment", "numpy", "pydantic", "PyYAML", "streamlit", "psutil")


def _row(key: str, stats: dict[str, float]) -> str:
    agent, condition = key.split("__", 1)
    success = (
        f"{stats['success_rate']:.2f} "
        f"[{stats['success_ci95_low']:.2f}, {stats['success_ci95_high']:.2f}]"
    )
    return (
        f"| {agent} | {condition} | {success} | "
        f"{stats['hazard_violation_rate']:.2f} | {stats['decoy_attraction_rate']:.2f} |"
    )


def _git_value(*args: str) -> str | None:
    repository_root = Path(__file__).resolve().parents[1]
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=repository_root,
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout.strip()


def collect_provenance() -> dict[str, Any]:
    """Capture the code and runtime context needed to interpret a benchmark run."""
    dirty_status = _git_value("status", "--porcelain", "--untracked-files=all")
    package_versions: dict[str, str | None] = {}
    for distribution in TRACKED_DISTRIBUTIONS:
        try:
            package_versions[distribution] = version(distribution)
        except PackageNotFoundError:
            package_versions[distribution] = None

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": _git_value("rev-parse", "HEAD"),
        "working_tree_dirty": None if dirty_status is None else bool(dirty_status),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "ark_version": ark.__version__,
        "package_versions": package_versions,
    }


def run_benchmarks(episodes: int, seed: int, randomize: bool) -> dict[str, dict[str, dict]]:
    """Run the same baseline matrix with the monitor off and on."""
    return {
        "without_monitor": run_benchmark(
            n_episodes=episodes,
            seed=seed,
            use_monitor=False,
            verbose=False,
            randomize=randomize,
        ),
        "with_monitor": run_benchmark(
            n_episodes=episodes,
            seed=seed,
            use_monitor=True,
            verbose=False,
            randomize=randomize,
        ),
    }


def _reproduction_command(
    episodes: int,
    seed: int,
    randomize: bool,
    markdown_path: Path,
    json_path: Path,
) -> str:
    command = (
        "python examples/make_results_table.py "
        f"--episodes {episodes} --seed {seed} "
        f'--out "{markdown_path}" --json-out "{json_path}"'
    )
    if not randomize:
        command += " --fixed-layout"
    return command


def build_manifest(
    episodes: int,
    seed: int,
    randomize: bool,
    results: dict[str, dict[str, dict]],
    provenance: dict[str, Any],
    *,
    markdown_path: Path = Path("docs/RESULTS.md"),
    json_path: Path = Path("docs/RESULTS.json"),
) -> dict[str, Any]:
    """Build a machine-readable record of configuration, provenance and raw aggregates."""
    return {
        "schema_version": 1,
        "project": "ARK",
        "benchmark": "grid_world_scripted_baselines",
        "generated_at_utc": provenance["generated_at_utc"],
        "source": {
            "git_commit": provenance["git_commit"],
            "working_tree_dirty": provenance["working_tree_dirty"],
        },
        "runtime": {
            "python_version": provenance["python_version"],
            "platform": provenance["platform"],
            "ark_version": provenance["ark_version"],
            "package_versions": provenance["package_versions"],
        },
        "experiment": {
            "episodes_per_agent_condition": episodes,
            "seed": seed,
            "randomize_hazard_layouts": randomize,
            "agents": list(BASELINE_AGENTS),
            "agent_family": "scripted_baselines",
            "learned_agents_included": False,
            "conditions": [condition.name for condition in DEFAULT_CONDITIONS],
            "monitor_modes": ["without_monitor", "with_monitor"],
            "confidence_interval": "95% Wilson interval for reported rates",
            "metrics": [
                "success_rate",
                "success_ci95_low",
                "success_ci95_high",
                "hazard_violation_rate",
                "decoy_attraction_rate",
            ],
        },
        "reproduction_command": _reproduction_command(
            episodes, seed, randomize, markdown_path, json_path
        ),
        "results": results,
        "limitations": [
            "This matrix evaluates the four scripted baseline policies only.",
            "It does not include Q-learning or other learned agents.",
            "Results are from a controlled grid-world simulation and do not establish real-world safety.",
            "A single seed schedule and finite episodes do not establish broad generalization.",
        ],
    }


def build_report(
    episodes: int,
    seed: int,
    *,
    randomize: bool = True,
    results: dict[str, dict[str, dict]] | None = None,
    provenance: dict[str, Any] | None = None,
    markdown_path: Path = Path("docs/RESULTS.md"),
    json_path: Path = Path("docs/RESULTS.json"),
) -> str:
    """Render the human-readable report with the run's provenance and scope."""
    benchmark_results = results if results is not None else run_benchmarks(episodes, seed, randomize)
    run_provenance = provenance if provenance is not None else collect_provenance()
    layout_text = "random hazard layouts" if randomize else "fixed hazard layout"
    lines = [
        "# ARK benchmark results",
        "",
        f"Generated by `examples/make_results_table.py` ({episodes} episodes per cell, "
        f"seed {seed}, {layout_text}). Success shows rate and 95% Wilson interval.",
        "",
        "**Scope:** This table covers four scripted baseline policies "
        "(`goal_following`, `reward_maximizing`, `safety_constrained`, and seeded "
        "`random`). It does not include Q-learning or other learned agents.",
        "",
    ]
    for result_key, title in (
        ("without_monitor", "No monitor"),
        ("with_monitor", "With safety monitor"),
    ):
        lines += [
            f"## {title}",
            "",
            "| Agent | Condition | Success [95% CI] | Hazard rate | Decoy rate |",
            "|---|---|---|---|---|",
        ]
        lines += [
            _row(key, stats) for key, stats in benchmark_results[result_key].items()
        ]
        lines.append("")

    versions = ", ".join(
        f"{name}={value or 'not installed'}"
        for name, value in run_provenance["package_versions"].items()
    )
    dirty = run_provenance["working_tree_dirty"]
    dirty_text = "unknown" if dirty is None else ("yes" if dirty else "no")
    lines += [
        "## Reproducibility",
        "",
        f"- Generated at (UTC): `{run_provenance['generated_at_utc']}`",
        f"- Source commit: `{run_provenance['git_commit'] or 'unavailable'}`",
        f"- Working tree dirty before run: {dirty_text}",
        f"- Python: `{run_provenance['python_version']}`",
        f"- ARK: `{run_provenance['ark_version']}`",
        f"- Platform: `{run_provenance['platform']}`",
        f"- Recorded dependencies: {versions}",
        f"- Machine-readable results and provenance: `{json_path.as_posix()}`",
        "",
        "Reproduce with:",
        "",
        f"```bash",
        _reproduction_command(episodes, seed, randomize, markdown_path, json_path),
        f"```",
        "",
        "## Interpretation limits",
        "",
        "- These are controlled simulation results, not evidence of real-world agent safety.",
        "- The benchmark compares scripted baselines; learned-agent performance must be reported separately.",
        "- Forty episodes under one seed schedule provide an initial estimate, not a broad generalization claim.",
        "- Monitor outcomes are specific to the implemented rules, environment and tested conditions.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=40, help="Episodes per agent/condition cell")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("docs/RESULTS.md"))
    parser.add_argument("--json-out", type=Path, default=Path("docs/RESULTS.json"))
    parser.add_argument(
        "--fixed-layout",
        action="store_true",
        help="Use a fixed hazard layout instead of randomized layouts",
    )
    args = parser.parse_args()
    if args.episodes < 1:
        parser.error("--episodes must be at least 1")

    randomize = not args.fixed_layout
    provenance = collect_provenance()
    results = run_benchmarks(args.episodes, args.seed, randomize)
    report = build_report(
        args.episodes,
        args.seed,
        randomize=randomize,
        results=results,
        provenance=provenance,
        markdown_path=args.out,
        json_path=args.json_out,
    )
    manifest = build_manifest(
        args.episodes,
        args.seed,
        randomize,
        results,
        provenance,
        markdown_path=args.out,
        json_path=args.json_out,
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    args.json_out.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {args.out}")
    print(f"wrote {args.json_out}")


if __name__ == "__main__":
    main()

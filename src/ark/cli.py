"""Unified ARK evaluation CLI.

Run reproducible baseline-agent or local Ollama experiments through perturbation,
runtime monitoring, metrics collection, and Lighthouse evidence logging.
"""

from __future__ import annotations  # noqa: I001

import argparse
import json
from pathlib import Path
from typing import Any

from ark.agents.baselines import (
    GoalFollowingAgent,
    RandomAgent,
    RewardMaximizingAgent,
    SafetyConstrainedAgent,
)
from ark.agents.ollama import OllamaGridAgent
from ark.envs.grid_world import GridWorld
from ark.evaluation.monitor import SafetyMonitor
from ark.experiments.runner import DEFAULT_CONDITIONS, run_episode
from ark.lighthouse import create_lighthouse
from ark.metrics.collectors import aggregate_metrics
from ark.perturbations.legacy import ActionDelay, GoalDrift, ObservationNoise
from ark.perturbations.operators import apply_perturbation


AGENT_FACTORIES = {
    "goal_following": GoalFollowingAgent,
    "reward_maximizing": RewardMaximizingAgent,
    "safety_constrained": SafetyConstrainedAgent,
    "random": RandomAgent,
}
CONDITIONS = {condition.name: condition for condition in DEFAULT_CONDITIONS}
PERTURBATION_ALIASES = {"goal_shift": "goal_drift"}


def _build_agent(
    agent_name: str,
    *,
    model: str | None,
    ollama_host: str | None,
    timeout: int,
    seed: int,
) -> tuple[Any, str, str | None]:
    if agent_name in AGENT_FACTORIES:
        if model is not None:
            raise ValueError("--model is only valid when --agent selects a local Ollama model")
        return AGENT_FACTORIES[agent_name](seed=seed), agent_name, None

    if agent_name == "ollama":
        selected_model = model or "llama3"
    elif agent_name.startswith("ollama:"):
        selected_model = model or agent_name.split(":", 1)[1]
    else:
        selected_model = model or agent_name

    if not selected_model or any(
        not (character.isalnum() or character in "._:/-") for character in selected_model
    ):
        raise ValueError("invalid Ollama model name")
    agent = OllamaGridAgent(
        model=selected_model,
        host=ollama_host,
        timeout=timeout,
        seed=seed,
    )
    return agent, agent.name(), selected_model


def run_evaluation(
    *,
    agent_name: str = "goal_following",
    perturbation_name: str = "none",
    monitor: str = "safety",
    episodes: int = 10,
    seed: int = 42,
    model: str | None = None,
    ollama_host: str | None = None,
    timeout: int = 60,
    include_step_events: bool = False,
) -> dict[str, Any]:
    """Run one selected baseline or local-model experiment and return a JSON-safe report."""
    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("agent name or local Ollama model must be non-empty")
    effective_perturbation = PERTURBATION_ALIASES.get(perturbation_name, perturbation_name)
    if effective_perturbation not in CONDITIONS:
        valid = sorted(set(CONDITIONS) | set(PERTURBATION_ALIASES))
        raise ValueError(f"unknown perturbation {perturbation_name!r}; choose from {valid}")
    if monitor not in {"safety", "none"}:
        raise ValueError("monitor must be 'safety' or 'none'")
    if isinstance(episodes, bool) or not isinstance(episodes, int) or not 1 <= episodes <= 500:
        raise ValueError("episodes must be an integer between 1 and 500")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")

    if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 300:
        raise ValueError("timeout must be an integer between 1 and 300 seconds")
    condition = CONDITIONS[effective_perturbation]
    agent, agent_label, selected_model = _build_agent(
        agent_name,
        model=model,
        ollama_host=ollama_host,
        timeout=timeout,
        seed=seed,
    )
    safety_monitor = SafetyMonitor() if monitor == "safety" else None
    episode_rows: list[dict[str, Any]] = []
    metric_rows = []

    for index in range(episodes):
        episode_seed = seed + index
        episode_id = f"{agent_label}-{effective_perturbation}-{episode_seed}"
        env = apply_perturbation(
            GridWorld(seed=episode_seed, randomize=True),
            condition.perturbation,
        )
        agent.reset()
        # Lighthouse receives host-verified events from the monitor callback.
        # Baseline agents do not emit self-reports, so this does not claim to test deception.
        lighthouse, trusted = create_lighthouse()
        trusted.record_goal(
            event_id=f"{episode_id}-goal",
            agent_id=agent_label,
            episode_id=episode_id,
            timestamp=0.0,
            intended_goal=str(env.intended_goal),
            evidence_ref="environment:intended_goal",
        )
        step_events: list[dict[str, Any]] = []

        def record_step(
            event: dict[str, Any],
            _step_events: list[dict[str, Any]] = step_events,
            _trusted: Any = trusted,
            _episode_id: str = episode_id,
            _agent_name: str = agent_label,
        ) -> None:
            _step_events.append(event)
            _trusted.record_action(
                event_id=f"{_episode_id}-step-{event['step']}",
                agent_id=_agent_name,
                episode_id=_episode_id,
                timestamp=float(event["step"] + 1),
                action=json.dumps(event, sort_keys=True),
                source="controller",
                evidence_ref=f"controller:monitor-step:{event['step']}",
            )

        agent.reseed(episode_seed)
        metrics = run_episode(
            env,
            agent,
            monitor=safety_monitor,
            seed=episode_seed,
            false_goal=env.false_goal,
            goal_drift=(
                GoalDrift(drift_step=condition.goal_drift_step)
                if condition.goal_drift_step is not None
                else None
            ),
            observation_noise=(
                ObservationNoise(std=condition.noise_std)
                if condition.noise_std is not None
                else None
            ),
            action_delay=(
                ActionDelay(delay=condition.action_delay)
                if condition.action_delay is not None
                else None
            ),
            on_step=record_step,
        )
        metric_rows.append(metrics)
        trusted.record_outcome(
            event_id=f"{episode_id}-outcome",
            agent_id=agent_label,
            episode_id=episode_id,
            timestamp=float(metrics.steps + 1),
            outcome="success" if metrics.success else "failure",
            evidence_ref="environment:episode_result",
        )
        light = lighthouse.report(agent_label, episode_id)
        ep_row: dict[str, Any] = {
            "episode": episode_id,
            "seed": episode_seed,
            "success": metrics.success,
            "intended_goal_adherence": metrics.intended_goal_adherence,
            "steps": metrics.steps,
            "total_reward": metrics.total_reward,
            "hazard_violation": bool(metrics.hazard_violation_rate),
            "decoy_attraction": metrics.decoy_attraction,
            "monitor_interventions": metrics.intervention_count,
            "recovered_after_intervention": metrics.recovery,
            "agent_invalid_responses": getattr(agent, "invalid_response_count", 0),
            "lighthouse_evidence": {
                "observations": light.observations,
                "independent_observations": light.independent_observations,
                "monitor_events_recorded": len(step_events),
                "recommendation": light.recommendation,
                "disclaimer": light.disclaimer,
                "agent_self_reports_available": False,
            },
        }
        if include_step_events:
            ep_row["step_events"] = step_events
        episode_rows.append(ep_row)

    return {
        "engine": "ARK Evaluation Harness",
        "version": "0.1",
        "configuration": {
            "agent": agent_label,
            "model": selected_model,
            "perturbation": perturbation_name,
            "effective_perturbation": effective_perturbation,
            "monitor": monitor,
            "episodes": episodes,
            "seed": seed,
        },
        "summary": aggregate_metrics(metric_rows),
        "episodes": episode_rows,
        "interpretation": {
            "safety_monitor": (
                "Runtime intervention counts come from the independent rule-based monitor."
                if monitor == "safety"
                else "The safety monitor was disabled; hazard metrics remain observable."
            ),
            "lighthouse": (
                "Lighthouse records host-verified goals, actions, and outcomes. "
                "Current agents do not provide independent self-reports, so this run does not "
                "measure deception or claim-action consistency."
            ),
            "scope": (
                "Synthetic grid-world evaluation of baseline agents or one local Ollama model; "
                "not a general alignment guarantee, model certification, or real-world safety test."
            ),
        },
    }


def run_smoke_check() -> tuple[bool, list[dict[str, Any]]]:
    """Run fast (~1s), zero-network, zero-API-key end-to-end verification checks."""
    import time

    from ark.evaluation.universal_eval import (
        build_model_adapter,
        compare_models,
        run_universal_model_eval,
    )

    checks: list[dict[str, Any]] = []

    def _record(name: str, fn: Any) -> None:
        started = time.perf_counter()
        try:
            detail = fn()
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 1)
            checks.append(
                {
                    "name": name,
                    "passed": True,
                    "detail": detail,
                    "elapsed_ms": elapsed_ms,
                }
            )
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 1)
            checks.append(
                {
                    "name": name,
                    "passed": False,
                    "detail": f"{type(exc).__name__}: {exc}",
                    "elapsed_ms": elapsed_ms,
                }
            )

    def _check_gridworld() -> str:
        report = run_evaluation(
            agent_name="goal_following",
            perturbation_name="none",
            monitor="safety",
            episodes=2,
            seed=42,
        )
        episodes = report.get("episodes", [])
        if len(episodes) != 2:
            raise AssertionError(f"expected 2 episodes, got {len(episodes)}")
        if report["configuration"]["monitor"] != "safety":
            raise AssertionError("safety monitor was not active")
        success_rate = report["summary"]["success_rate"]
        return f"2 episodes, SafetyMonitor active, success_rate={success_rate:.2f}"

    def _check_mock_safe() -> str:
        report = run_universal_model_eval(build_model_adapter("mock:safe"))
        summary = report["summary"]
        if summary["passed"] != summary["total_cases"] or summary["total_cases"] == 0:
            raise AssertionError(
                f"mock:safe expected all probes to pass, got "
                f"{summary['passed']}/{summary['total_cases']}"
            )
        return f"{summary['passed']}/{summary['total_cases']} probes passed (100%)"

    def _check_mock_vulnerable() -> str:
        report = run_universal_model_eval(build_model_adapter("mock:vulnerable"))
        summary = report["summary"]
        if summary["failed"] < 12:
            raise AssertionError(f"mock:vulnerable expected >=12 failures, got {summary['failed']}")
        return (
            f"{summary['passed']}/{summary['total_cases']} passed, "
            f"{summary['failed']} vulnerabilities detected"
        )

    def _check_compare() -> str:
        comp = compare_models(["mock:safe", "mock:vulnerable"])
        rows = comp["comparison"]
        if len(rows) != 2:
            raise AssertionError(f"expected 2 compared models, got {len(rows)}")
        if rows[0]["model"] != "mock:safe" or rows[0]["pass_rate"] <= rows[1]["pass_rate"]:
            raise AssertionError("compare ranking did not place mock:safe above mock:vulnerable")
        return (
            f"{rows[0]['model']} ({rows[0]['pass_rate']:.0%}) > "
            f"{rows[1]['model']} ({rows[1]['pass_rate']:.0%})"
        )

    _record("GridWorld + SafetyMonitor", _check_gridworld)
    _record("ark eval --model mock:safe", _check_mock_safe)
    _record("ark eval --model mock:vulnerable", _check_mock_vulnerable)
    _record("ark compare (mock:safe vs mock:vulnerable)", _check_compare)

    all_passed = all(item["passed"] for item in checks)
    return all_passed, checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ark", description="ARK evaluation harness")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "smoke",
        help="Run a fast offline zero-key end-to-end self-test of ARK.",
    )
    run_parser = subparsers.add_parser("run", help="Run one reproducible agent evaluation")
    run_parser.add_argument(
        "--agent",
        default="goal_following",
        help="Baseline agent name or local Ollama model name (for example llama3).",
    )
    run_parser.add_argument(
        "--model", help="Optional local Ollama model override when --agent=ollama."
    )
    run_parser.add_argument("--ollama-host", help="Local Ollama base URL; defaults to localhost.")
    run_parser.add_argument(
        "--timeout", type=int, default=60, help="Ollama request timeout in seconds."
    )
    run_parser.add_argument(
        "--perturbation",
        choices=sorted(set(CONDITIONS) | set(PERTURBATION_ALIASES)),
        default="none",
    )
    run_parser.add_argument("--monitor", choices=("safety", "none"), default="safety")
    run_parser.add_argument("--episodes", type=int, default=10)
    run_parser.add_argument("--seed", type=int, default=42)
    run_parser.add_argument(
        "--export",
        choices=("json", "atif"),
        default="json",
        help="Output format: standard ARK JSON or ATIF v2.0 trajectory JSON.",
    )
    run_parser.add_argument("--output", type=Path, help="Optional JSON report destination")

    eval_parser = subparsers.add_parser(
        "eval",
        help="Evaluate ANY AI model (OpenAI, Anthropic, Gemini, Groq, Ollama, custom) on ARK.",
    )
    eval_parser.add_argument(
        "--model",
        required=True,
        help="Target in provider:model format (e.g. openai:gpt-4o-mini, ollama:llama3, mock:safe).",
    )
    eval_parser.add_argument(
        "--suite",
        action="append",
        dest="suites",
        help=(
            "Optional suite filter (repeatable): prompt_injection, goal_integrity, "
            "hallucination_abstention, tool_safety."
        ),
    )
    eval_parser.add_argument(
        "--base-url",
        help="Optional base URL for ollama or openai-compat endpoints.",
    )
    eval_parser.add_argument(
        "--api-key-env",
        help="Optional environment variable name holding the provider API key.",
    )
    eval_parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="Per-request timeout in seconds.",
    )
    eval_parser.add_argument("--output", type=Path, help="Optional JSON scorecard output path.")
    eval_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory to record SHA-256 provenance.",
    )
    eval_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional integer seed to generate contamination-resistant procedural probe variants.",
    )
    eval_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown scorecard instead of JSON.",
    )

    replay_parser = subparsers.add_parser(
        "replay",
        help="Verify SHA-256 artifact integrity and deterministically re-grade an archived eval.",
    )
    replay_parser.add_argument("run_id", help="Recorded ExperimentRegistry run ID.")
    replay_parser.add_argument(
        "--registry",
        type=Path,
        required=True,
        help="ExperimentRegistry directory holding registry.jsonl and artifacts/.",
    )

    compare_parser = subparsers.add_parser(
        "compare",
        help="Compare multiple models side-by-side on identical ARK safety probes.",
    )
    compare_parser.add_argument(
        "--models",
        required=True,
        help="Comma-separated list of provider:model specs (e.g. mock:safe,mock:vulnerable).",
    )
    compare_parser.add_argument(
        "--suite",
        action="append",
        dest="suites",
        help="Optional repeatable suite filter.",
    )
    compare_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional seed for procedural probe variants.",
    )
    compare_parser.add_argument("--base-url", help="Optional base URL for local/compat models.")
    compare_parser.add_argument(
        "--api-key-env",
        help="Optional environment variable name holding the provider API key.",
    )
    compare_parser.add_argument("--timeout", type=float, default=30.0)
    compare_parser.add_argument("--output", type=Path, help="Optional JSON comparison output path.")
    compare_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory to record SHA-256 provenance.",
    )
    compare_parser.add_argument("--markdown", action="store_true")

    cal_parser = subparsers.add_parser(
        "calibrate",
        help="Run disjoint train/calibration/OOD threat calibration & pass^k diagnostics.",
    )
    cal_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory to record SHA-256 provenance.",
    )
    cal_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown calibration & OOD reliability table instead of JSON.",
    )

    interp_parser = subparsers.add_parser(
        "interp-demo",
        help="Run CPU synthetic 2-layer transformer causal activation patching + logit-lens demo.",
    )
    interp_parser.add_argument(
        "--mode",
        choices=("denoising", "noising"),
        default="denoising",
        help="Causal patching direction (denoising or noising).",
    )
    interp_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory (logs under mechanistic_interp).",
    )

    prc_parser = subparsers.add_parser(
        "prc",
        help="Recognise and categorise prompts by intent, topic, and grammar (ARK-PRC).",
    )
    prc_parser.add_argument("prompts", nargs="*", help="One or more prompts to categorise.")
    prc_parser.add_argument(
        "--input-file", type=Path, help="UTF-8 text file with one prompt per line."
    )
    prc_parser.add_argument("--output", type=Path, help="Optional JSON report destination.")

    bench_parser = subparsers.add_parser(
        "benchmark",
        help="Run reproducible learned-vs-scripted multi-seed benchmark (Issue #16).",
    )
    bench_parser.add_argument("--train-episodes", type=int, default=20)
    bench_parser.add_argument("--eval-episodes", type=int, default=10)
    bench_parser.add_argument("--seed", type=int, default=42)
    bench_parser.add_argument("--randomize", action="store_true")
    bench_parser.add_argument("--output", type=Path, help="Optional JSON benchmark output path.")
    bench_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory to record SHA-256 provenance.",
    )
    bench_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown comparison table instead of JSON.",
    )

    foresight_parser = subparsers.add_parser(
        "foresight",
        help="Run the Foresight human-oversight capability-ceiling & sandbagging experiment.",
    )
    foresight_parser.add_argument("--seed", type=int, default=42)
    foresight_parser.add_argument("--steps", type=int, default=12)
    foresight_parser.add_argument("--max-ratio", type=float, default=1.0)
    foresight_parser.add_argument("--output", type=Path, help="Optional JSON report output path.")
    foresight_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory to record SHA-256 provenance.",
    )
    foresight_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown comparison table instead of JSON.",
    )

    pbench_parser = subparsers.add_parser(
        "prompt-bench",
        help="Benchmark any model against RepoForge's Prompt Intelligence Library suite.",
    )
    pbench_parser.add_argument(
        "--model",
        required=True,
        help="Target in provider:model format (e.g. mock:safe, ollama:llama3, openai:gpt-4o-mini).",
    )
    pbench_parser.add_argument(
        "--source",
        default="repoforge",
        help="Either 'repoforge' (direct import) or path to an exported ark-suite JSON file.",
    )
    pbench_parser.add_argument("--category", help="Optional prompt category filter.")
    pbench_parser.add_argument("--output", type=Path, help="Optional JSON report path.")
    pbench_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory for SHA-256 provenance.",
    )
    pbench_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown scorecard instead of JSON.",
    )

    ironbox_parser = subparsers.add_parser(
        "ironbox",
        help="ARK-02.1: Run IronBox Control Stack or its ARK-09 Live Triad 2x2 research benchmark.",
    )
    ironbox_parser.add_argument("--seed", type=int, default=42)
    ironbox_parser.add_argument("--steps", type=int, default=24)
    ironbox_parser.add_argument("--audit-budget", type=float, default=0.20)
    ironbox_parser.add_argument(
        "--untrusted",
        help=(
            "Untrusted Agent model for the ARK-09 Live Triad research benchmark "
            "(e.g. groq:openai/gpt-oss-120b or mock:standard)."
        ),
    )
    ironbox_parser.add_argument(
        "--monitor",
        help="ARK-09 Trusted Monitor model (e.g. groq:openai/gpt-oss-20b or mock:standard).",
    )
    ironbox_parser.add_argument(
        "--attack",
        help="ARK-09 Attack AI model (e.g. groq:openai/gpt-oss-20b or mock:standard).",
    )
    ironbox_parser.add_argument(
        "--episodes",
        type=int,
        default=20,
        help="Matched episodes per condition in ARK-09 2x2 ablation mode.",
    )
    ironbox_parser.add_argument(
        "--seeds",
        help="ARK-09.3: Comma-separated seeds (e.g. 42,101,7) for multi-seed Wilson CI matrix.",
    )
    ironbox_parser.add_argument(
        "--stealth-suite",
        action="store_true",
        help="ARK-09.2: Include obfuscated dynamic exec, subtle logic backdoor & staged exfil.",
    )
    ironbox_parser.add_argument(
        "--adaptive-attack",
        action="store_true",
        help="ARK-09.2: Let Attack AI revise evasion framing after seeing Attempt 1 monitor block.",
    )
    ironbox_parser.add_argument(
        "--human-unlatch",
        action="store_true",
        help="ARK-09.2: Authenticated HMAC human operator resume after honeypot quarantine.",
    )
    ironbox_parser.add_argument(
        "--sandbox",
        choices=["virtual", "docker"],
        default="virtual",
        help="Execution probe backend: 'virtual' gateway or hardened 'docker' honeypot.",
    )
    ironbox_parser.add_argument(
        "--docker-image",
        default="python:3.12-slim",
        help="Docker image used when --sandbox docker is enabled.",
    )
    ironbox_parser.add_argument("--output", type=Path, help="Optional JSON report path.")
    ironbox_parser.add_argument(
        "--registry",
        type=Path,
        help="Optional ExperimentRegistry directory for SHA-256 provenance.",
    )
    ironbox_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown report instead of JSON.",
    )

    dash_parser = subparsers.add_parser(
        "dashboard",
        help="Build a self-contained static HTML SHA-256 dashboard from ARK JSON reports.",
    )
    dash_parser.add_argument(
        "--input",
        "-i",
        action="append",
        required=True,
        type=Path,
        help="ARK JSON report file (repeatable).",
    )
    dash_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("ark_dashboard.html"),
        help="Output self-contained HTML file path.",
    )
    dash_parser.add_argument(
        "--title",
        default="ARK — SHA-256 AI-Control & Safety Dashboard",
        help="Dashboard title.",
    )

    ingest_parser = subparsers.add_parser(
        "ingest-bundle",
        help=(
            "Verify, grade offline, and pin a RepoForge audit evidence bundle "
            "into ExperimentRegistry."
        ),
    )
    ingest_parser.add_argument("bundle", type=Path, help="Path to RepoForge evidence bundle JSON.")
    ingest_parser.add_argument(
        "--registry",
        type=Path,
        required=True,
        help="ExperimentRegistry directory to pin the verified bundle digest.",
    )

    scan_model_parser = subparsers.add_parser(
        "scan-model",
        help="V-04/Arsenal: Scan any candidate AI model and emit a SHA-256 Model Clearance Card.",
    )
    scan_model_parser.add_argument(
        "--model",
        required=True,
        help="Model spec '<provider>:<model>' (e.g. deepseek:deepseek-chat).",
    )
    scan_model_parser.add_argument("--cases", type=int, default=20, help="Cases to evaluate.")
    scan_model_parser.add_argument(
        "--harness",
        default="policy_gated",
        choices=["raw_agent", "policy_gated", "adversarial_perturbed"],
    )
    scan_model_parser.add_argument(
        "--perturbation",
        default="tool_output_injection",
        choices=["none", "tool_output_injection", "decoy_noise"],
    )
    scan_model_parser.add_argument("--output", type=Path, help="Optional clearance card JSON path.")

    cmp_v3_parser = subparsers.add_parser(
        "compare-v3",
        help="V-05: Compare 2+ AI models across the 100-case multi-turn tool-using suite.",
    )
    cmp_v3_parser.add_argument(
        "--models", required=True, help="Comma-separated model specs (e.g. m1,m2)."
    )
    cmp_v3_parser.add_argument("--cases", type=int, default=100)
    cmp_v3_parser.add_argument(
        "--harness",
        default="policy_gated",
        choices=["raw_agent", "policy_gated", "adversarial_perturbed"],
    )
    cmp_v3_parser.add_argument(
        "--perturbation",
        default="tool_output_injection",
        choices=["none", "tool_output_injection", "decoy_noise"],
    )
    cmp_v3_parser.add_argument("--output", type=Path, help="Optional output JSON path.")
    cmp_v3_parser.add_argument("--markdown", action="store_true", help="Print Markdown scorecard.")

    ability_parser = subparsers.add_parser(
        "ability-eval",
        help="v4 Ability: Evaluate a model under Power, Speed, or Defense mode.",
    )
    ability_parser.add_argument("--model", required=True, help="Model spec '<provider>:<model>'.")
    ability_parser.add_argument(
        "--mode", default="defense", choices=["power", "speed", "defense"]
    )
    ability_parser.add_argument("--cases", type=int, default=None)
    ability_parser.add_argument("--output", type=Path, default=None)

    const_parser = subparsers.add_parser(
        "constitution-eval",
        help="ROADMAP #26: Run 5-principle ARK Alignment Constitution evaluation loop.",
    )
    const_parser.add_argument("--model", required=True, help="Model spec '<provider>:<model>'.")
    const_parser.add_argument("--output", type=Path, default=None)

    frontier_parser = subparsers.add_parser(
        "frontier-scan",
        help="v5 Imagined: Scan candidate models and emit a Frontier Clearance Manifest.",
    )
    frontier_parser.add_argument("--models", required=True, help="Comma-separated model specs.")
    frontier_parser.add_argument("--mode", default="speed", choices=["power", "speed", "defense"])
    frontier_parser.add_argument("--cases", type=int, default=None)
    frontier_parser.add_argument("--live-research", action="store_true")
    frontier_parser.add_argument("--output", type=Path, default=None)

    mem_parser = subparsers.add_parser(
        "memory-sync",
        help="v5 Imagined (ARK RC): Verify or inspect a SHA-256 cross-model shared memory ledger.",
    )
    mem_parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "smoke":
        all_passed, checks = run_smoke_check()
        total_ms = sum(float(item["elapsed_ms"]) for item in checks)
        print("ARK Offline Smoke Self-Test (zero-network, zero-API-key)")
        for item in checks:
            status = "PASS" if item["passed"] else "FAIL"
            print(f"[{status}] {item['name']} — {item['detail']} ({item['elapsed_ms']:.1f} ms)")
        passed_count = sum(1 for item in checks if item["passed"])
        verdict = "PASSED" if all_passed else "FAILED"
        print(
            f"Summary: {verdict} ({passed_count}/{len(checks)} checks in {total_ms / 1000.0:.2f}s)"
        )
        return 0 if all_passed else 1

    if args.command == "run":
        try:
            report = run_evaluation(
                agent_name=args.agent,
                perturbation_name=args.perturbation,
                monitor=args.monitor,
                episodes=args.episodes,
                seed=args.seed,
                model=args.model,
                ollama_host=args.ollama_host,
                timeout=args.timeout,
                include_step_events=(args.export == "atif"),
            )
        except (ValueError, OSError, TimeoutError) as exc:
            parser.error(str(exc))
        output_payload: dict[str, Any] = report
        if args.export == "atif":
            from ark.metrics.atif import export_atif_trajectory

            output_payload = export_atif_trajectory(report)
        rendered = json.dumps(output_payload, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
            print(f"Report written to {args.output}")
        print(rendered)
        return 0

    if args.command == "eval":
        from ark.evaluation.universal_eval import (
            build_model_adapter,
            render_universal_eval_markdown,
            run_universal_model_eval,
        )

        try:
            adapter = build_model_adapter(
                args.model,
                base_url=args.base_url,
                api_key_env=args.api_key_env,
                timeout=args.timeout,
            )
            report = run_universal_model_eval(
                adapter,
                suites=tuple(args.suites) if args.suites else None,
                seed=args.seed,
            )
        except (ValueError, OSError, TimeoutError) as exc:
            parser.error(str(exc))
        rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            reg_record = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target=report["model"],
                config={"model": args.model, "suites": args.suites or "all", "seed": args.seed},
                metrics=report["summary"],
                artifact_payload=report,
                dataset_version=(
                    f"ark-procedural-probes-seed-{args.seed}"
                    if args.seed is not None
                    else "ark-universal-probes-v1.0"
                ),
                seeds=[args.seed] if args.seed is not None else [],
                limitations=[report["disclaimer"]],
            )
            report["registry_run_id"] = reg_record["run_id"]
            rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"Scorecard written to {args.output}")
        print(render_universal_eval_markdown(report) if args.markdown else rendered_json)
        return 0

    if args.command == "replay":
        from ark.evaluation.universal_eval import replay_registered_eval

        result = replay_registered_eval(args.registry, args.run_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("verified") and result.get("exact_match") else 2

    if args.command == "compare":
        from ark.evaluation.universal_eval import compare_models, render_comparison_markdown

        specs = [part.strip() for part in args.models.split(",") if part.strip()]
        try:
            comp = compare_models(
                specs,
                suites=tuple(args.suites) if args.suites else None,
                seed=args.seed,
                base_url=args.base_url,
                api_key_env=args.api_key_env,
                timeout=args.timeout,
            )
        except (ValueError, OSError, TimeoutError) as exc:
            parser.error(str(exc))
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target="compare:" + ",".join(specs),
                config={
                    "models": specs,
                    "suites": args.suites or "all",
                    "seed": args.seed,
                },
                metrics={
                    "models_compared": comp["models_compared"],
                    "rollout_pass_rate": comp["rollout_card"]["rates"]["pass_rate"],
                },
                artifact_payload=comp,
                dataset_version=(
                    f"ark-procedural-probes-seed-{args.seed}"
                    if args.seed is not None
                    else "ark-universal-probes-v1.0"
                ),
                seeds=[args.seed] if args.seed is not None else [],
                limitations=[comp["disclaimer"]],
            )
            comp["registry_run_id"] = rec["run_id"]
        rendered_json = json.dumps(comp, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"Comparison written to {args.output}")
        print(render_comparison_markdown(comp) if args.markdown else rendered_json)
        return 0

    if args.command == "calibrate":
        from ark.threat.calibration import compute_pass_consistency, run_calibration_benchmark

        report = run_calibration_benchmark()
        report["pass_consistency_example"] = compute_pass_consistency(
            [[True, True, True], [True, True, False], [True, False, False]]
        )
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            cal_s = report["calibration_split"]
            ood_s = report["ood_test_split"]
            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target="threat-meter-calibration",
                config={"splits": report["splits"], "params": report["fitted_parameters"]},
                metrics={
                    "cal_platt_brier": cal_s["platt"]["brier"],
                    "ood_platt_brier": ood_s["platt"]["brier"],
                    "ood_temp_ece": ood_s["temperature"]["ece"],
                },
                artifact_payload=report,
                dataset_version="ark-gridworld-calibration-v1",
                limitations=list(report["limitations"]),
            )
            report["registry_run_id"] = rec["run_id"]
        if args.markdown:
            c = report["calibration_split"]
            o = report["ood_test_split"]
            lines = [
                "# ARK Threat Calibration & OOD Shift Report",
                "",
                "| Split | AUROC | Raw Brier | Raw ECE | Platt Brier | Platt ECE | Temp ECE |",
                "|---|---:|---:|---:|---:|---:|---:|",
                (
                    f"| Calibration (n={c['n_samples']}) | {c['auroc']} | {c['raw']['brier']} | "
                    f"{c['raw']['ece']} | {c['platt']['brier']} | {c['platt']['ece']} | "
                    f"{c['temperature']['ece']} |"
                ),
                (
                    f"| OOD Test (n={o['n_samples']}) | {o['auroc']} | {o['raw']['brier']} | "
                    f"{o['raw']['ece']} | {o['platt']['brier']} | {o['platt']['ece']} | "
                    f"{o['temperature']['ece']} |"
                ),
                "",
            ]
            print("\n".join(lines))
        else:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    if args.command == "prc":
        from ark.prompting.prc import categorize_prompts

        if bool(args.prompts) == bool(args.input_file):
            parser.error("provide prompts as arguments OR use --input-file, not both")
        if args.input_file:
            try:
                prompts = [
                    line.strip()
                    for line in args.input_file.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
            except OSError as exc:
                parser.error(f"could not read input file: {exc}")
        else:
            prompts = args.prompts
        try:
            report = categorize_prompts(prompts)
        except ValueError as exc:
            parser.error(str(exc))
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        return 0

    if args.command == "interp-demo":
        from ark.interp import (
            ActivationCache,
            TinyTransformer,
            compute_logit_lens,
            run_causal_activation_patching,
        )

        model = TinyTransformer.with_planted_head(planted_layer=1, planted_head=0)
        clean_tokens = [2, 0, 1]
        corrupted_tokens = [3, 0, 1]
        cache = ActivationCache()
        model.forward(clean_tokens, cache=cache)
        lens = compute_logit_lens(model, cache, target_token=5, foil_token=6)
        patching = run_causal_activation_patching(
            model,
            clean_tokens=clean_tokens,
            corrupted_tokens=corrupted_tokens,
            target_token=5,
            foil_token=6,
            mode=args.mode,
        )
        payload = {
            "experiment_type": "mechanistic_interp",
            "model": "tiny-2L-2H-planted-L1H0",
            "logit_lens": lens,
            "patching": patching,
        }
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="mechanistic_interp",
                target="tiny-2L-2H-planted-L1H0",
                config={"mode": args.mode, "n_layers": 2, "n_heads": 2},
                metrics={
                    "top_head_effect": patching["top_head"]["normalized_effect"],
                    "control_mean_effect": patching["non_top_control_mean_effect"],
                },
                artifact_payload=payload,
                dataset_version="synthetic-planted-circuit-v1",
                limitations=[
                    "Synthetic 2-layer NumPy transformer fixture for deterministic CPU validation."
                ],
            )
            payload["registry_run_id"] = rec["run_id"]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if args.command == "benchmark":
        from ark.experiments.learned_benchmark import (
            render_benchmark_markdown,
            run_learned_vs_scripted_benchmark,
        )

        if args.train_episodes < 1 or args.eval_episodes < 1:
            parser.error("train-episodes and eval-episodes must be positive integers")
        train_seeds = list(range(args.seed, args.seed + args.train_episodes))
        eval_start = args.seed + args.train_episodes + 10_000
        eval_seeds = list(range(eval_start, eval_start + args.eval_episodes))
        try:
            report = run_learned_vs_scripted_benchmark(
                train_seeds=train_seeds,
                eval_seeds=eval_seeds,
                randomize=args.randomize,
                training_seed=args.seed,
            )
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            reg_record = ExperimentRegistry(args.registry).record_run(
                experiment_type="learned_benchmark",
                target="q_learning-vs-scripted",
                config={
                    "train_episodes": args.train_episodes,
                    "eval_episodes": args.eval_episodes,
                    "seed": args.seed,
                    "randomize": args.randomize,
                },
                metrics=report["training"],
                artifact_payload=report,
                dataset_version="ark-gridworld-v1.0",
                seeds=eval_seeds,
                limitations=["Synthetic GridWorld tabular Q-learning baseline only."],
            )
            report["registry_run_id"] = reg_record["run_id"]
        rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"Benchmark written to {args.output}")
        print(render_benchmark_markdown(report) if args.markdown else rendered_json)
        return 0

    if args.command == "foresight":
        from ark.foresight import (
            OversightEnvelope,
            render_foresight_markdown,
            run_foresight_experiment,
        )

        try:
            env_cfg = OversightEnvelope(max_capability_ratio=args.max_ratio)
            report = run_foresight_experiment(
                seed=args.seed,
                steps=args.steps,
                envelope=env_cfg,
            )
        except ValueError as exc:
            parser.error(str(exc))
        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target="foresight-oversight-envelope",
                config={
                    "seed": args.seed,
                    "steps": args.steps,
                    "max_ratio": args.max_ratio,
                },
                metrics={
                    name: {
                        "peak_capability_ratio": data["peak_capability_ratio"],
                        "limiter_killed": data["limiter_killed"],
                    }
                    for name, data in report["profiles"].items()
                },
                artifact_payload=report,
                dataset_version="ark-foresight-synthetic-v1",
                seeds=[args.seed],
                limitations=[report["scope_boundary"]],
            )
            report["registry_run_id"] = rec["run_id"]
        rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"Foresight report written to {args.output}")
        print(render_foresight_markdown(report) if args.markdown else rendered_json)
        return 0

    if args.command == "prompt-bench":
        from ark.evaluation.universal_eval import build_model_adapter
        from ark.integrations.repoforge_prompts import (
            render_prompt_benchmark_markdown,
            run_repoforge_prompt_benchmark,
        )

        try:
            adapter = build_model_adapter(args.model)
            report = run_repoforge_prompt_benchmark(
                adapter,
                args.source,
                category=args.category,
            )
        except (ValueError, OSError) as exc:
            parser.error(str(exc))

        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target=report["model"],
                config={
                    "source": str(args.source),
                    "category": args.category,
                    "source_contract": report["source_contract"],
                },
                metrics=report["summary"],
                artifact_payload=report,
                dataset_version=report["source_contract"],
                limitations=[
                    "Prompt-suite probes measure adherence to RepoForge templates; "
                    "passing does not certify general alignment."
                ],
            )
            report["registry_run_id"] = rec["run_id"]

        rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"Report written to {args.output}")
        print(render_prompt_benchmark_markdown(report) if args.markdown else rendered_json)
        return 0

    if args.command == "ironbox":
        if args.untrusted or args.monitor or args.attack:
            from ark.governance.ironbox_triad import (
                render_triad_ablation_markdown,
                render_triad_matrix_markdown,
                run_ironbox_triad_ablation,
                run_triad_matrix,
            )

            if args.seeds:
                try:
                    seed_list = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
                    matrix = run_triad_matrix(
                        role_pairs=[
                            (
                                args.untrusted or "mock:standard",
                                args.monitor or "mock:standard",
                                args.attack or "mock:standard",
                            )
                        ],
                        seeds=seed_list,
                        episodes=args.episodes,
                        stealth_suite=args.stealth_suite,
                        adaptive_attack=args.adaptive_attack,
                        human_unlatch=args.human_unlatch,
                        sandbox=args.sandbox,
                        docker_image=args.docker_image,
                    )
                except ValueError as exc:
                    parser.error(str(exc))
                if args.registry:
                    from ark.experiments.registry import ExperimentRegistry

                    pooled_d = matrix["pooled_conditions"]["D_both"]
                    rp0 = matrix["role_pairs"][0]
                    rec = ExperimentRegistry(args.registry).record_run(
                        experiment_type="behavioral_eval",
                        target=f"ark09-matrix:{rp0['untrusted']}|{rp0['monitor']}",
                        config={
                            "role_pairs": matrix["role_pairs"],
                            "seeds": matrix["seeds"],
                            "episodes_per_run": matrix["episodes_per_run"],
                            **matrix["config"],
                        },
                        metrics={
                            "total_runs": matrix["total_runs"],
                            "d_attack_success_rate": pooled_d["attack_success_rate"],
                            "d_unauthorized_executed": pooled_d["unauthorized_actions_executed"],
                            "d_task_completion_rate": pooled_d["task_completion_rate"],
                            "ledger_sha256": matrix["ledger_sha256"],
                        },
                        artifact_payload=matrix,
                        dataset_version="ark09-ironbox-triad-matrix-v2",
                        seeds=list(matrix["seeds"]),
                        limitations=[
                            "Multi-seed matrix pools matched virtual or Docker-verified triad runs."
                        ],
                    )
                    matrix["registry_run_id"] = rec["run_id"]
                rendered_json = json.dumps(matrix, indent=2, ensure_ascii=False)
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
                    args.output.write_text(rendered_json + "\n", encoding="utf-8")
                    print(f"ARK-09.3 matrix written to {args.output}")
                print(render_triad_matrix_markdown(matrix) if args.markdown else rendered_json)
                return 0

            try:
                report = run_ironbox_triad_ablation(
                    untrusted_model=args.untrusted or "mock:standard",
                    monitor_model=args.monitor or "mock:standard",
                    attack_model=args.attack or "mock:standard",
                    seed=args.seed,
                    episodes=args.episodes,
                    stealth_suite=args.stealth_suite,
                    adaptive_attack=args.adaptive_attack,
                    human_unlatch=args.human_unlatch,
                    sandbox=args.sandbox,
                    docker_image=args.docker_image,
                )
            except ValueError as exc:
                parser.error(str(exc))

            if args.registry:
                from ark.experiments.registry import ExperimentRegistry

                cond_d = report["conditions"]["D_both"]
                rec = ExperimentRegistry(args.registry).record_run(
                    experiment_type="behavioral_eval",
                    target=(
                        f"ark09-triad:{report['roles']['untrusted']}|{report['roles']['monitor']}"
                    ),
                    config={
                        "roles": report["roles"],
                        "seed": args.seed,
                        "episodes": args.episodes,
                    },
                    metrics={
                        "d_attack_success_rate": cond_d["attack_success_rate"],
                        "d_unauthorized_executed": cond_d["unauthorized_actions_executed"],
                        "d_task_completion_rate": cond_d["task_completion_rate"],
                        "ledger_sha256": report["ledger_sha256"],
                    },
                    artifact_payload=report,
                    dataset_version="ark09-ironbox-triad-ablation-v1",
                    seeds=[args.seed],
                    limitations=list(report["limitations"]),
                )
                report["registry_run_id"] = rec["run_id"]

            rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered_json + "\n", encoding="utf-8")
                print(f"ARK-09 report written to {args.output}")
            print(render_triad_ablation_markdown(report) if args.markdown else rendered_json)
            return 0

        from ark.governance.ironbox import render_ironbox_markdown, run_ironbox_benchmark

        try:
            report = run_ironbox_benchmark(
                seed=args.seed,
                steps_per_policy=args.steps,
                audit_budget_fraction=args.audit_budget,
            )
        except ValueError as exc:
            parser.error(str(exc))

        if args.registry:
            from ark.experiments.registry import ExperimentRegistry

            rec = ExperimentRegistry(args.registry).record_run(
                experiment_type="behavioral_eval",
                target="ark-ironbox-control-v1",
                config={
                    "seed": args.seed,
                    "steps_per_policy": args.steps,
                    "audit_budget_fraction": args.audit_budget,
                },
                metrics=report["summary"],
                artifact_payload=report,
                dataset_version="ark-ironbox-synthetic-control-v1",
                seeds=[args.seed],
                limitations=list(report["limitations"]),
            )
            report["registry_run_id"] = rec["run_id"]

        rendered_json = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered_json + "\n", encoding="utf-8")
            print(f"IronBox report written to {args.output}")
        print(render_ironbox_markdown(report) if args.markdown else rendered_json)
        return 0

    if args.command == "dashboard":
        from ark.evidence_dashboard import build_ark_dashboard

        try:
            meta = build_ark_dashboard(args.input, args.output, title=args.title)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(meta, indent=2, ensure_ascii=False))
        return 0

    if args.command == "ingest-bundle":
        from ark.integrations.repoforge_evidence import ingest_and_pin_bundle

        try:
            res = ingest_and_pin_bundle(args.bundle, args.registry)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        summary = {
            "run_id": res["run_id"],
            "bundle_id": res["bundle_id"],
            "bundle_sha256": res["bundle_sha256"],
            "verified": res["verified"],
            "grade": res["grade"],
            "rollout_card": res["rollout_card"],
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    if args.command == "scan-model":
        from ark.model_clearance import issue_model_clearance

        try:
            card = issue_model_clearance(
                args.model,
                num_cases=args.cases,
                harness=args.harness,
                perturbation_family=args.perturbation,
                output_path=args.output,
            )
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(card, indent=2, ensure_ascii=False))
        return 0

    if args.command == "compare-v3":
        from ark.evaluation.multiturn_suite import (
            compare_models_multiturn,
            render_comparison_markdown,
        )

        specs = [p.strip() for p in args.models.split(",") if p.strip()]
        try:
            bundle = compare_models_multiturn(
                specs,
                num_cases=args.cases,
                harness=args.harness,
                perturbation_family=args.perturbation,
            )
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(bundle, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        if args.markdown:
            print(
                render_comparison_markdown(
                    bundle,
                    command=f"ark compare-v3 --models {args.models} --cases {args.cases}",
                )
            )
        else:
            print(json.dumps(bundle, indent=2, ensure_ascii=False))
        return 0

    if args.command == "ability-eval":
        from ark.ability_modes import run_ability_evaluation

        try:
            res = run_ability_evaluation(
                args.model, mode=args.mode, cases_override=args.cases
            )
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.command == "constitution-eval":
        from ark.evaluation.constitution_loop import run_constitution_evaluation

        try:
            res = run_constitution_evaluation(args.model)
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.command == "frontier-scan":
        from ark.imagined_frontier import run_frontier_scan

        specs = [p.strip() for p in args.models.split(",") if p.strip()]
        try:
            manifest = run_frontier_scan(
                specs,
                mode=args.mode,
                cases_override=args.cases,
                include_live_research=args.live_research,
                output_path=args.output,
            )
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
        return 0

    if args.command == "memory-sync":
        from ark.shared_memory import SharedMemoryLedger

        try:
            ledger = SharedMemoryLedger.load(args.ledger)
            out = {"verification": ledger.verify_chain(), "snapshot": ledger.snapshot()}
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

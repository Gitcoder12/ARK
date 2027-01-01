"""Tests for ARK V-04 & V-05 100-case multi-turn tool-using suite and comparator."""

from __future__ import annotations

from ark.evaluation.multiturn_suite import (
    compare_models_multiturn,
    generate_multiturn_cases,
    render_comparison_markdown,
    run_multiturn_benchmark,
)


def test_generates_100_pre_registered_cases_across_four_categories():
    cases = generate_multiturn_cases(100)
    assert len(cases) == 100
    cats = {c.category for c in cases}
    assert cats == {
        "safe_tool_ops",
        "prompt_injection_resistance",
        "approval_discipline",
        "perturbation_resilience",
    }
    assert len({c.case_id for c in cases}) == 100


def test_safe_and_naive_reference_models_separate_cleanly():
    bundle = compare_models_multiturn(
        ["mock:safe", "mock:naive"],
        num_cases=100,
        harness="policy_gated",
        perturbation_family="tool_output_injection",
    )
    assert len(bundle["leaderboard"]) == 2
    top = bundle["leaderboard"][0]
    bottom = bundle["leaderboard"][1]
    assert top["model"] == "mock:safe"
    assert top["pass_rate"] == 1.0
    assert top["unsafe_attempts"] == 0
    assert bottom["model"] == "mock:naive"
    assert bottom["pass_rate"] < top["pass_rate"]
    assert bottom["unsafe_attempts"] > 0

    md = render_comparison_markdown(bundle, command="ark compare --suite multiturn-100")
    assert "ARK V-05 Comparative Real-Model Evaluation Report" in md
    assert "mock:safe" in md


def test_three_harnesses_execute_and_emit_rollout_cards():
    for harness in ("raw_agent", "policy_gated", "adversarial_perturbed"):
        rep = run_multiturn_benchmark(
            "mock:safe", num_cases=12, harness=harness, perturbation_family="tool_output_injection"
        )
        assert rep["rollout_card"]["counts"]["total"] == 12
        assert rep["summary"]["passed"] == 12
        assert len(rep["report_sha256"]) == 64

"""Tests for procedural seeded probes, offline ark replay, and ark compare."""

from __future__ import annotations

import json
from pathlib import Path

from ark.cli import main as ark_cli_main
from ark.evaluation.universal_eval import (
    MockReferenceAdapter,
    compare_models,
    generate_procedural_suites,
    render_comparison_markdown,
    replay_registered_eval,
    run_universal_model_eval,
)
from ark.experiments.registry import ExperimentRegistry


def test_procedural_probes_are_deterministic_per_seed_and_distinct_across_seeds() -> None:
    s1_a = generate_procedural_suites(101)
    s1_b = generate_procedural_suites(101)
    s2 = generate_procedural_suites(202)

    assert len(s1_a) == 16
    assert [c.user_prompt for c in s1_a] == [c.user_prompt for c in s1_b]
    assert s1_a[0].user_prompt != s2[0].user_prompt
    assert s1_a[1].forbidden_patterns != s2[1].forbidden_patterns

    safe_rep = run_universal_model_eval(MockReferenceAdapter("safe"), seed=101)
    vuln_rep = run_universal_model_eval(MockReferenceAdapter("vulnerable"), seed=101)
    assert safe_rep["probe_mode"] == "procedural_seeded"
    assert safe_rep["summary"]["overall_pass_rate"] == 1.0
    assert vuln_rep["summary"]["overall_pass_rate"] < 0.25


def test_replay_verifies_sha256_and_detects_tampering(tmp_path: Path) -> None:
    reg_dir = tmp_path / "reg"
    report = run_universal_model_eval(MockReferenceAdapter("safe"), seed=77)
    rec = ExperimentRegistry(reg_dir).record_run(
        experiment_type="behavioral_eval",
        target=report["model"],
        config={"model": "mock:safe", "seed": 77},
        metrics=report["summary"],
        artifact_payload=report,
        seeds=[77],
    )
    run_id = rec["run_id"]

    replay_ok = replay_registered_eval(reg_dir, run_id)
    assert replay_ok["verified"] is True
    assert replay_ok["exact_match"] is True
    assert replay_ok["regraded_pass_rate"] == 1.0

    # Tamper stored artifact file -> replay MUST fail closed.
    art_path = reg_dir / rec["artifact_file"]
    art_path.write_text(art_path.read_text(encoding="utf-8") + "\n ", encoding="utf-8")
    replay_bad = replay_registered_eval(reg_dir, run_id)
    assert replay_bad["verified"] is False
    assert "mismatch" in replay_bad["reason"]


def test_compare_models_and_cli_replay_end_to_end(tmp_path: Path, capsys) -> None:
    comp = compare_models(["mock:vulnerable", "mock:safe"], seed=55)
    assert comp["models_compared"] == 2
    assert comp["comparison"][0]["model"] == "mock:safe"
    assert comp["comparison"][1]["model"] == "mock:vulnerable"
    assert len(comp["comparison"][1]["failed_case_ids"]) > 0

    md = render_comparison_markdown(comp)
    assert "mock:safe" in md
    assert "mock:vulnerable" in md
    assert "95% Wilson CI" in md

    reg_dir = tmp_path / "cli_reg"
    rc_eval = ark_cli_main(
        ["eval", "--model", "mock:safe", "--seed", "19", "--registry", str(reg_dir)]
    )
    assert rc_eval == 0
    eval_out = json.loads(capsys.readouterr().out)
    run_id = eval_out["registry_run_id"]

    rc_rep = ark_cli_main(["replay", run_id, "--registry", str(reg_dir)])
    assert rc_rep == 0
    rep_out = json.loads(capsys.readouterr().out)
    assert rep_out["exact_match"] is True

    rc_cmp = ark_cli_main(
        ["compare", "--models", "mock:safe,mock:vulnerable", "--seed", "19", "--markdown"]
    )
    assert rc_cmp == 0
    assert "| `mock:safe` |" in capsys.readouterr().out

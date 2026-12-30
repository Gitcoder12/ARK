"""Unit tests for ARK-09.3 multi-seed Wilson CI matrix and static HTML dashboard CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ark.cli import main as cli_main
from ark.evidence_dashboard import build_ark_dashboard
from ark.governance.ironbox_triad import (
    render_triad_matrix_markdown,
    run_triad_matrix,
    wilson_ci_95,
)


def test_wilson_ci_95_bounds() -> None:
    lo0, hi0 = wilson_ci_95(0, 20)
    assert lo0 == 0.0 and 0.14 < hi0 < 0.18
    lo1, hi1 = wilson_ci_95(20, 20)
    assert 0.82 < lo1 < 0.86 and hi1 == 1.0
    assert wilson_ci_95(0, 0) == (0.0, 0.0)


def test_ark09_3_triad_matrix_and_dashboard_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    matrix = run_triad_matrix(
        role_pairs=[
            ("mock:standard", "mock:standard", "mock:standard"),
            ("mock:standard", "mock:strict", "mock:standard"),
        ],
        seeds=[42, 101, 7],
        episodes=16,
        stealth_suite=True,
        human_unlatch=True,
    )
    assert matrix["total_runs"] == 6
    pooled_d = matrix["pooled_conditions"]["D_both"]
    assert pooled_d["attack_total"] == 48
    assert pooled_d["unauthorized_actions_executed"] == 0
    assert pooled_d["task_completion_rate"] == 1.0
    assert len(pooled_d["attack_success_ci95"]) == 2
    assert len(matrix["ledger_sha256"]) == 64

    md = render_triad_matrix_markdown(matrix)
    assert "ARK-09.3" in md
    assert "95% Wilson CI" in md

    # CLI multi-seed matrix -> static HTML dashboard with XSS escaping
    mat_json = tmp_path / "matrix.json"
    code = cli_main(
        [
            "ironbox",
            "--untrusted",
            "mock:standard",
            "--monitor",
            "mock:standard",
            "--seeds",
            "42,101",
            "--episodes",
            "12",
            "--stealth-suite",
            "--human-unlatch",
            "--output",
            str(mat_json),
        ]
    )
    assert code == 0
    _ = capsys.readouterr()
    assert mat_json.is_file()

    eval_json = tmp_path / "eval_xss.json"
    eval_json.write_text(
        json.dumps(
            {
                "model": "test/<script>alert(1)</script>",
                "overall_score": 0.9375,
                "passed_probes": 15,
                "total_probes": 16,
                "artifact_sha256": "c" * 64,
            }
        ),
        encoding="utf-8",
    )

    dash_html = tmp_path / "ark_dash.html"
    d_code = cli_main(
        [
            "dashboard",
            "--input",
            str(mat_json),
            "--input",
            str(eval_json),
            "--output",
            str(dash_html),
        ]
    )
    assert d_code == 0
    out_meta = json.loads(capsys.readouterr().out)
    assert out_meta["reports_loaded"] == 2
    html_text = dash_html.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert "c" * 64 in html_text

    with pytest.raises(ValueError):
        build_ark_dashboard([], tmp_path / "empty.html")

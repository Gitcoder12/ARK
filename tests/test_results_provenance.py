import importlib.util
import json
from pathlib import Path

_module_path = Path(__file__).resolve().parents[1] / "examples" / "make_results_table.py"
_module_spec = importlib.util.spec_from_file_location("ark_results_generator", _module_path)
if _module_spec is None or _module_spec.loader is None:
    raise ImportError(f"Unable to load benchmark generator from {_module_path}")
_results_module = importlib.util.module_from_spec(_module_spec)
_module_spec.loader.exec_module(_results_module)
build_manifest = _results_module.build_manifest
build_report = _results_module.build_report


def _sample_results():
    metrics = {
        "success_rate": 0.5,
        "success_ci95_low": 0.2,
        "success_ci95_high": 0.8,
        "hazard_violation_rate": 0.1,
        "decoy_attraction_rate": 0.2,
    }
    return {
        "without_monitor": {"goal_following__none": metrics},
        "with_monitor": {"goal_following__none": metrics},
    }


def _sample_provenance():
    return {
        "generated_at_utc": "2026-12-06T00:00:00+00:00",
        "git_commit": "abc123",
        "working_tree_dirty": False,
        "python_version": "3.13.0",
        "platform": "test-platform",
        "ark_version": "0.6.0",
        "package_versions": {"numpy": "2.0.0"},
    }


def test_manifest_records_scripted_scope_and_raw_results():
    results = _sample_results()
    manifest = build_manifest(
        episodes=40,
        seed=42,
        randomize=True,
        results=results,
        provenance=_sample_provenance(),
    )

    assert manifest["source"]["git_commit"] == "abc123"
    assert manifest["runtime"]["python_version"] == "3.13.0"
    assert manifest["experiment"]["agent_family"] == "scripted_baselines"
    assert manifest["experiment"]["learned_agents_included"] is False
    assert manifest["results"] == results
    assert manifest["experiment"]["episodes_per_agent_condition"] == 40


def test_report_writes_manifest_and_uses_real_newlines(tmp_path):
    json_path = tmp_path / "RESULTS.json"
    report = build_report(
        episodes=40,
        seed=42,
        randomize=False,
        results=_sample_results(),
        provenance=_sample_provenance(),
        markdown_path=Path("docs/RESULTS.md"),
        json_path=json_path,
    )

    assert "Source commit: `abc123`" in report
    assert "does not include Q-learning" in report
    assert "--fixed-layout" in report
    assert "docs/RESULTS.json" in report
    assert "\n## Scope" in report
    assert r"\n## Scope" not in report
    assert json.loads(json_path.read_text(encoding="utf-8"))["source"]["git_commit"] == "abc123"

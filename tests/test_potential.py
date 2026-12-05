from pathlib import Path

from ark.potential import scan_research_potential


def test_ark_scan_labels_evidence_and_does_not_write(tmp_path: Path):
    (tmp_path / "src" / "ark" / "evaluation").mkdir(parents=True)
    (tmp_path / "tests" / "evaluation").mkdir(parents=True)
    (tmp_path / "src" / "ark" / "evaluation" / "monitor.py").write_text(
        "class Monitor: pass\n", encoding="utf-8"
    )
    (tmp_path / "tests" / "evaluation" / "test_monitor.py").write_text(
        "def test_monitor(): pass\n", encoding="utf-8"
    )
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    report = scan_research_potential(tmp_path)
    after = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    assert before == after
    assert report["mode"] == "read_only_research_capability_inventory"
    assert report["limits"]["target_code_executed"] is False
    area = next(a for a in report["inventory"]["research_areas"]
                if a["id"] == "evaluation_and_benchmarks")
    assert area["status"] == "observed_with_tests"


def test_ark_unknown_is_not_claimed_absent(tmp_path: Path):
    report = scan_research_potential(tmp_path)
    assert report["inventory"]["counts"]["areas_not_observed"] == len(
        report["inventory"]["research_areas"]
    )
    assert all("not found" in text.lower() or "not observed" in text.lower()
               or "does not" in text.lower() for text in report["interpretation"])

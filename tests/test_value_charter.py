"""Regression tests for ARK value-charter integrity accounting."""

from ark.alignment.charter import ValueCharter


def test_integrity_measures_retained_baseline_not_current_size():
    charter = ValueCharter("expanded", ["A", "B", "C"])

    assert charter.integrity_against(["A", "B"]) == 1.0


def test_integrity_detects_removed_baseline_principles():
    charter = ValueCharter("drifted", ["A"])

    assert charter.integrity_against(["A", "B", "C"]) == 1 / 3


def test_integrity_is_case_and_whitespace_insensitive():
    charter = ValueCharter("normalized", ["  Preserve Safety  ", "New principle"])

    assert charter.integrity_against(["preserve safety"]) == 1.0


def test_empty_baseline_has_no_retention_loss():
    charter = ValueCharter("new", ["A"])

    assert charter.integrity_against([]) == 1.0


def test_empty_current_charter_loses_nonempty_baseline():
    charter = ValueCharter("empty", [])

    assert charter.integrity_against(["A", "B"]) == 0.0

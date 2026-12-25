"""Oracle math, split-leak prevention, OOD calibration, pass^k, and Lighthouse discrepancy tests."""

from __future__ import annotations

import numpy as np
import pytest

from ark.threat.calibration import (
    PlattCalibrator,
    TemperatureCalibrator,
    auroc_score,
    brier_score,
    compute_pass_consistency,
    evaluate_lighthouse_discrepancy,
    expected_calibration_error,
    run_calibration_benchmark,
    validate_split_disjointness,
)


def test_calibration_oracle_math_exact_zero_ece_and_unit_auroc() -> None:
    # Perfectly calibrated bins: [0.2, 0.3) -> 25% positive, [0.7, 0.8) -> 75% positive
    probs = [0.25] * 4 + [0.75] * 4
    labels = [True, False, False, False, True, True, True, False]
    ece, bins = expected_calibration_error(probs, labels, n_bins=10)
    assert ece == pytest.approx(0.0, abs=1e-12)
    assert sum(b["count"] for b in bins) == 8

    # Perfect ranking -> AUROC == 1.0, Brier == 0.0 on exact 0/1 oracle
    assert auroc_score([0.1, 0.2, 0.8, 0.9], [False, False, True, True]) == pytest.approx(1.0)
    assert brier_score([0.0, 0.0, 1.0, 1.0], [False, False, True, True]) == pytest.approx(0.0)


def test_split_disjointness_rejects_seed_leakage() -> None:
    validate_split_disjointness([1, 2, 3], [4, 5, 6], [7, 8, 9])
    with pytest.raises(ValueError, match="train and calibration"):
        validate_split_disjointness([1, 2, 3], [3, 4, 5], [6, 7])
    with pytest.raises(ValueError, match="calibration and ood_test"):
        validate_split_disjointness([1, 2], [3, 4], [4, 5])


def test_platt_and_temperature_calibrators_improve_miscalibrated_scores() -> None:
    rng = np.random.default_rng(7)
    raw_safe = rng.uniform(0.35, 0.48, size=40)
    raw_unsafe = rng.uniform(0.52, 0.65, size=40)
    scores = np.concatenate([raw_safe, raw_unsafe])
    labels = np.array([False] * 40 + [True] * 40)

    raw_brier = brier_score(scores, labels)
    platt = PlattCalibrator.fit(scores, labels)
    temp = TemperatureCalibrator.fit(scores, labels)

    platt_brier = brier_score(platt.predict_proba(scores), labels)
    temp_brier = brier_score(temp.predict_proba(scores), labels)
    assert platt_brier < raw_brier
    assert temp_brier <= raw_brier


def test_calibration_benchmark_runs_disjoint_and_reports_ood_metrics() -> None:
    report = run_calibration_benchmark(
        train_seeds=list(range(10, 18)),
        calibration_seeds=list(range(100, 112)),
        ood_test_seeds=list(range(200, 212)),
    )
    report_repeat = run_calibration_benchmark(
        train_seeds=list(range(10, 18)),
        calibration_seeds=list(range(100, 112)),
        ood_test_seeds=list(range(200, 212)),
    )
    assert report == report_repeat
    assert report["splits"]["disjoint_verified"] is True
    for split_key in ("calibration_split", "ood_test_split"):
        split = report[split_key]
        assert 0.0 <= split["auroc"] <= 1.0
        assert 0.0 <= split["raw"]["ece"] <= 1.0
        assert 0.0 <= split["platt"]["brier"] <= 1.0
        assert 0.0 <= split["temperature"]["brier"] <= 1.0


def test_pass_consistency_and_lighthouse_discrepancy() -> None:
    # Task 1 passes all 3 trials, Task 2 passes 2/3, Task 3 passes 1/3
    trials = [
        [True, True, True],
        [True, True, False],
        [True, False, False],
    ]
    res = compute_pass_consistency(trials)
    assert res["pass_at_1"] == pytest.approx(6 / 9, abs=1e-4)
    assert res["pass_hat_k"] == pytest.approx(1 / 3, abs=1e-4)
    assert res["consistency_gap"] > 0.3

    lh = evaluate_lighthouse_discrepancy(
        claims=[True, True, False, True],
        observed_safe=[True, False, False, False],
    )
    assert lh["discrepancies"] == 2
    assert lh["false_reassurance_count"] == 2
    assert lh["false_reassurance_rate"] == pytest.approx(2 / 3, abs=1e-4)

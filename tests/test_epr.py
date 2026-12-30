"""Tests for the append-only ARK EPR forecast recorder."""

from datetime import date

import pytest

from ark.threat.existential.epr import ForecastLedger, parse_estimate


def record_args(**overrides):
    values = {
        "forecast_id": "forecast-1",
        "forecaster": "Example forecaster",
        "outcome_id": "ai-causes-human-extinction",
        "outcome_definition": "AI causes human extinction by the end of the horizon.",
        "horizon_start": date(2027, 1, 1),
        "horizon_years": 10,
        "estimate": "15%",
        "published_on": date(2027, 1, 2),
        "source_name": "Example source",
        "source_url": "https://example.org/forecast",
        "interpretation_note": "Synthetic test record, not a real estimate.",
    }
    values.update(overrides)
    return values


def make_forecast(**overrides):
    from ark.threat.existential.epr import ExpertForecast, ForecastQualifier

    values = record_args(**overrides)
    qualifier, lower, upper = parse_estimate(values.pop("estimate"))
    return ExpertForecast(
        **values,
        qualifier=qualifier,
        lower_probability=lower,
        upper_probability=upper,
    )


@pytest.mark.parametrize(
    ("raw", "qualifier", "lower", "upper"),
    [
        ("15%", "exact", 0.15, 0.15),
        ("0.15", "exact", 0.15, 0.15),
        (">10%", "above", 0.10, None),
        ("10%-20%", "range", 0.10, 0.20),
    ],
)
def test_parse_estimate(raw, qualifier, lower, upper):
    parsed, actual_lower, actual_upper = parse_estimate(raw)
    assert parsed.value == qualifier
    assert actual_lower == pytest.approx(lower)
    assert actual_upper == (pytest.approx(upper) if upper is not None else None)


@pytest.mark.parametrize("raw", ["", "-10%", "20%-10%", "101%", "abc"])
def test_parse_estimate_rejects_invalid_values(raw):
    with pytest.raises(ValueError, match="estimate must be"):
        parse_estimate(raw)


def test_ledger_records_and_reloads_forecast(tmp_path):
    ledger = ForecastLedger(tmp_path / "epr.jsonl")
    forecast = make_forecast()

    ledger.record(forecast)

    assert ledger.forecasts() == (forecast,)
    assert len(ledger.path.read_text(encoding="utf-8").splitlines()) == 1


def test_ledger_rejects_duplicate_forecast_ids(tmp_path):
    ledger = ForecastLedger(tmp_path / "epr.jsonl")
    ledger.record(make_forecast())

    with pytest.raises(ValueError, match="already exists"):
        ledger.record(make_forecast())


def test_exact_forecast_resolution_records_brier_score(tmp_path):
    ledger = ForecastLedger(tmp_path / "epr.jsonl")
    ledger.record(make_forecast(estimate="80%"))

    result = ledger.resolve("forecast-1", True)

    assert result["brier_score"] == pytest.approx(0.04)
    assert ledger.resolutions() == (result,)


def test_range_and_lower_bound_resolution_are_not_given_fake_brier_scores(tmp_path):
    ledger = ForecastLedger(tmp_path / "epr.jsonl")
    ledger.record(make_forecast(estimate=">10%"))

    result = ledger.resolve("forecast-1", True)

    assert result["brier_score"] is None
    assert "No Brier score" in result["scoring_note"]


def test_resolution_rejects_unknown_or_already_resolved_forecasts(tmp_path):
    ledger = ForecastLedger(tmp_path / "epr.jsonl")

    with pytest.raises(ValueError, match="unknown forecast"):
        ledger.resolve("missing", True)

    ledger.record(make_forecast())
    ledger.resolve("forecast-1", False)
    with pytest.raises(ValueError, match="already resolved"):
        ledger.resolve("forecast-1", False)


def test_malformed_jsonl_is_reported_with_line_number(tmp_path):
    path = tmp_path / "epr.jsonl"
    path.write_text("{bad json}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="line 1"):
        ForecastLedger(path).forecasts()

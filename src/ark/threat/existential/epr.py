"""Append-only recorder for attributed AI-extinction probability forecasts.

EPR records who made an estimate, what outcome they meant, and the exact
forecast horizon. It does not turn a collection of opinions into an objective
probability of human extinction.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from ark.threat.existential.core import (
    ExpertForecast,
    ForecastQualifier,
    brier_score,
)


class ForecastLedger:
    """Append-only JSONL ledger for attributed forecasts and resolved outcomes."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        for line_number, line in enumerate(
            self.path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSON in EPR ledger at line {line_number}"
                ) from exc
            if not isinstance(event, dict) or event.get("event_type") not in {
                "forecast",
                "resolution",
            }:
                raise ValueError(f"invalid EPR event at line {line_number}")
            events.append(event)
        return events

    def forecasts(self) -> tuple[ExpertForecast, ...]:
        """Return all validated forecast records in insertion order."""
        return tuple(
            ExpertForecast.from_dict(event["forecast"])
            for event in self._events()
            if event["event_type"] == "forecast"
        )

    def resolutions(self) -> tuple[dict[str, Any], ...]:
        """Return outcome-resolution events without rewriting forecast history."""
        return tuple(
            event for event in self._events() if event["event_type"] == "resolution"
        )

    def record(self, forecast: ExpertForecast) -> None:
        """Append a validated forecast; existing forecast IDs cannot be replaced."""
        if not isinstance(forecast, ExpertForecast):
            raise TypeError("forecast must be an ExpertForecast")
        if any(item.forecast_id == forecast.forecast_id for item in self.forecasts()):
            raise ValueError(f"forecast_id already exists: {forecast.forecast_id}")
        self._append(
            {
                "event_type": "forecast",
                "recorded_on": date.today().isoformat(),
                "forecast": {
                    "forecast_id": forecast.forecast_id,
                    "forecaster": forecast.forecaster,
                    "outcome_id": forecast.outcome_id,
                    "outcome_definition": forecast.outcome_definition,
                    "horizon_start": forecast.horizon_start.isoformat(),
                    "horizon_years": forecast.horizon_years,
                    "qualifier": forecast.qualifier.value,
                    "lower_probability": forecast.lower_probability,
                    "upper_probability": forecast.upper_probability,
                    "published_on": forecast.published_on.isoformat(),
                    "source_name": forecast.source_name,
                    "source_url": forecast.source_url,
                    "interpretation_note": forecast.interpretation_note,
                },
            }
        )

    def resolve(self, forecast_id: str, outcome_occurred: bool) -> dict[str, Any]:
        """Append a resolved outcome; score exact point forecasts with Brier score."""
        if not isinstance(outcome_occurred, bool):
            raise TypeError("outcome_occurred must be bool")
        forecast = next(
            (item for item in self.forecasts() if item.forecast_id == forecast_id),
            None,
        )
        if forecast is None:
            raise ValueError(f"unknown forecast_id: {forecast_id}")
        if any(
            item.get("forecast_id") == forecast_id for item in self.resolutions()
        ):
            raise ValueError(f"forecast already resolved: {forecast_id}")
        probability = forecast.point_probability
        score = (
            brier_score(probability, outcome_occurred)
            if probability is not None
            else None
        )
        event = {
            "event_type": "resolution",
            "forecast_id": forecast_id,
            "resolved_on": date.today().isoformat(),
            "outcome_occurred": outcome_occurred,
            "brier_score": score,
            "scoring_note": (
                "Exact point forecast scored with Brier score."
                if score is not None
                else "No Brier score: the recorded estimate was a range or lower bound."
            ),
        }
        self._append(event)
        return event

    def _append(self, event: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")


def parse_estimate(value: str) -> tuple[ForecastQualifier, float, float | None]:
    """Parse exact ('15%'), lower-bound ('>15%'), or range ('10%-20%') estimates."""
    raw = value.strip().replace(" ", "")

    def probability(part: str) -> float:
        is_percent = part.endswith("%")
        number = float(part[:-1] if is_percent else part)
        result = number / 100.0 if is_percent else number
        if not 0.0 <= result <= 1.0:
            raise ValueError("probability must be between 0 and 1 (or 0% and 100%)")
        return result

    try:
        if raw.startswith(">"):
            return ForecastQualifier.ABOVE, probability(raw[1:]), None
        if "-" in raw:
            lower_text, upper_text = raw.split("-", maxsplit=1)
            lower, upper = probability(lower_text), probability(upper_text)
            if upper < lower:
                raise ValueError("range upper bound must be >= lower bound")
            return ForecastQualifier.RANGE, lower, upper
        exact = probability(raw)
        return ForecastQualifier.EXACT, exact, exact
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "estimate must be exact (15%), a lower bound (>15%), or a range (10%-20%)"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    """Run the EPR forecast-recording CLI."""
    parser = argparse.ArgumentParser(
        prog="ark-epr",
        description="Record attributed AI-extinction probability forecasts.",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=Path("data/epr_ledger.jsonl"),
        help="Append-only JSONL ledger path (default: data/epr_ledger.jsonl).",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    record = commands.add_parser("record", help="Record an attributed forecast.")
    record.add_argument("--id", required=True, dest="forecast_id")
    record.add_argument("--forecaster", required=True)
    record.add_argument("--outcome-id", required=True)
    record.add_argument("--outcome", required=True, dest="outcome_definition")
    record.add_argument("--horizon-start", required=True, type=date.fromisoformat)
    record.add_argument("--horizon-years", required=True, type=int)
    record.add_argument("--estimate", required=True)
    record.add_argument("--published-on", required=True, type=date.fromisoformat)
    record.add_argument("--source-name", required=True)
    record.add_argument("--source-url", required=True)
    record.add_argument("--note", required=True, dest="interpretation_note")

    commands.add_parser("list", help="List recorded forecasts and resolutions.")

    resolve = commands.add_parser("resolve", help="Record a resolved binary outcome.")
    resolve.add_argument("--id", required=True, dest="forecast_id")
    resolve.add_argument(
        "--outcome-occurred", choices=("yes", "no"), required=True
    )

    args = parser.parse_args(argv)
    ledger = ForecastLedger(args.ledger)

    try:
        if args.command == "record":
            qualifier, lower, upper = parse_estimate(args.estimate)
            forecast = ExpertForecast(
                forecast_id=args.forecast_id,
                forecaster=args.forecaster,
                outcome_id=args.outcome_id,
                outcome_definition=args.outcome_definition,
                horizon_start=args.horizon_start,
                horizon_years=args.horizon_years,
                qualifier=qualifier,
                lower_probability=lower,
                upper_probability=upper,
                published_on=args.published_on,
                source_name=args.source_name,
                source_url=args.source_url,
                interpretation_note=args.interpretation_note,
            )
            ledger.record(forecast)
            print(f"Recorded forecast: {forecast.forecast_id}")
            print("This is an attributed judgment, not an ARK extinction probability.")
            return 0

        if args.command == "resolve":
            result = ledger.resolve(
                args.forecast_id, args.outcome_occurred == "yes"
            )
            print(json.dumps(result, indent=2))
            return 0

        resolutions = {
            item["forecast_id"]: item for item in ledger.resolutions()
        }
        for forecast in ledger.forecasts():
            if forecast.qualifier is ForecastQualifier.ABOVE:
                estimate = f"> {forecast.lower_probability:.1%}"
            elif forecast.qualifier is ForecastQualifier.RANGE:
                estimate = (
                    f"{forecast.lower_probability:.1%}–{forecast.upper_probability:.1%}"
                )
            else:
                estimate = f"{forecast.lower_probability:.1%}"
            resolution = resolutions.get(forecast.forecast_id)
            status = (
                f"resolved={resolution['outcome_occurred']}, "
                f"Brier={resolution['brier_score']}"
                if resolution
                else "unresolved"
            )
            print(
                f"{forecast.forecast_id}: {estimate}; {forecast.forecaster}; "
                f"{forecast.outcome_id}; {forecast.horizon_years}y; {status}"
            )
        if not ledger.forecasts():
            print("No forecasts recorded.")
        return 0
    except (TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

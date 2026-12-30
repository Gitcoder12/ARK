# ARK EPR — Extinction Probability Recorder

EPR is an append-only register for **attributed probability forecasts** about
clearly defined AI-related catastrophic or extinction outcomes. It records who
made an estimate, the exact event definition, the time horizon, publication
date, source, and whether the estimate was exact, a lower bound, or a range.

EPR does **not** claim that ARK knows the true probability of human extinction.
It does not average incompatible estimates, turn a lower bound into an exact
number, or mix forecasts into the Observatory's evidence-pressure index.

## Record a forecast

From the repository root:

```powershell
ark-epr record --id forecaster-2027-a --forecaster "Forecaster Name" --outcome-id ai-causes-human-extinction --outcome "AI causes human extinction within ten years beginning 2027-01-01" --horizon-start 2027-01-01 --horizon-years 10 --estimate ">10%" --published-on 2027-01-02 --source-name "Published interview" --source-url "https://example.org/source" --note "Attributed personal judgment; not an ARK estimate."
```

Estimate formats:
- `15%` or `0.15`: exact point estimate.
- `>10%`: lower-bound estimate; not converted to exactly 10%.
- `10%-20%`: range; not converted to a midpoint.

The default ledger is `data/epr_ledger.jsonl`. Override it with
`--ledger path\to\ledger.jsonl`.

## Review and resolve

```powershell
ark-epr list
ark-epr resolve --id forecaster-2027-a --outcome-occurred no
```

A Brier score is recorded only for an exact point forecast after its binary
outcome is resolved. Range and lower-bound forecasts remain recorded but are
not assigned an invented point score.

## Relationship to the Observatory

- **EPR:** who forecast what probability, for which event and horizon?
- **Existential-Risk Observatory:** what sourced evidence and control gaps are
  currently observed across risk pathways?
- **Signal-pressure index:** an evidence-prioritization score from 0–100, not a
  probability of extinction.
- **Forecast consensus:** only comparable exact forecasts for the same event
  and horizon can be pooled, and the current Observatory requires at least
  three distinct forecasters. Distinct names do not prove statistical
  independence.

The JSONL ledger is append-only through the CLI. Corrections should be added as
new, explicitly documented records in a future version rather than silently
rewriting historical forecasts.

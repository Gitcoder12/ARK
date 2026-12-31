# XRF — Cross-Disciplinary Research Feed

XRF is ARK's independent research discovery stream for fields outside AI and computer science. Its purpose is to identify mechanisms that may inspire testable ARK experiments.

## Scope

The first release searches neuroscience, biology/immunology, control theory, distributed systems, physics/complex systems, ecology, mathematics/formal methods, and safety engineering.

XRF is kept separate from AIF. Its JSON records, refresh schedule, categories, and Markdown report are independent.

## Record design

Each paper stores its source metadata and a cautious ARK translation hypothesis:

- Original field, title, authors, publication date, DOI and source provider.
- Abstract-derived mechanism summary.
- Transfer hypothesis and target ARK stage.
- A proposed bounded experiment.
- Evidence status and implementation status.

The generated transfer hypothesis is a research prompt, not a validated scientific conclusion. Human review is required before an experiment is accepted.

## Refresh

Run:

`python scripts/update_xrf_feed.py`

The updater queries OpenAlex and Crossref, deduplicates by DOI, validates records, and writes:

- `data/research_feed_xrf.json`
- `docs/research-feed-xrf.md`

If all provider queries fail or no records are returned, existing output files are preserved. Partial provider failures are recorded in the JSON payload.

## Evidence and safety boundaries

- A provider record does not prove peer review, replication, or scientific correctness.
- Keyword classification is approximate and should be reviewed.
- XRF does not merge its raw records into AIF.
- Papers are never executed and do not automatically generate code changes.
- No transfer hypothesis is treated as a safety guarantee.

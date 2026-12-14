# ARK AGI Race Observatory

## Purpose

The AGI Race Observatory is an evidence registry for tracking exact model versions and claims about three distinct milestones:

- **AGI:** broad, adaptable competence across diverse cognitive domains.
- **ASI:** capability materially beyond strong human experts across a broad set of domains.
- **RSI:** recursive self-improvement demonstrated through repeated, measurable improvement cycles.

It does not predict which organization will win, scrape the web, run model evaluations, or certify AGI automatically. It records evidence and reviewer decisions so claims can be compared over time.

## Evidence status

| Status | Meaning |
|---|---|
| claimed | A developer, researcher, or model has made the claim |
| demonstrated | A described evaluation shows some relevant capability |
| independently_verified | An external evaluator reports supporting evidence |
| reproducible | Independent teams reproduce the result under documented conditions |
| validated | A named independent human reviewer accepts the record against a versioned ARK protocol |

The status is not a numerical score. A model with more records is not automatically more capable.

## Operational criteria (initial protocol)

These are proposed research criteria, not a universally accepted scientific definition. Version and preregister every evaluation before comparing models.

### AGI — ARK-AGI-0.1

Evidence should cover breadth across materially different cognitive domains; adaptation to unfamiliar tasks; robustness across task formats and contexts; sustained multi-step task completion with bounded human assistance; held-out evaluations, transparent baselines, error analysis and independent replication.

A single benchmark, impressive demo, exam score or self-report is insufficient.

### ASI — ARK-ASI-0.1

Evidence should cover performance materially beyond strong human experts on a broad, predeclared domain suite; replication across independent evaluators and task distributions; robustness, calibration and meaningful error analysis; resource and assistance accounting; and no reliance on a single narrow leaderboard or cherry-picked demonstration.

The term superintelligence is contested; the protocol must state which dimensions are measured.

### RSI — ARK-RSI-0.1

Evidence should cover a documented baseline and exact version; a traceable cycle in which the system contributes to designing, implementing, training or evaluating an improved successor; measurable improvement on predeclared held-out evaluations; repeated cycles with regression checks and resource accounting; independent reproduction; and explicit reporting of human contribution, tools, data, compute and selection effects.

Automated prompt tuning, a model describing how it might improve, or a one-off code suggestion is not by itself evidence of recursive self-improvement.

## Validation gate

The implementation requires a named evaluator (not self-reported, model, or company), a versioned criteria identifier, written methodology, at least two distinct HTTPS evidence domains, and a dated evaluation record.

This is only a minimum data-quality gate. Different domains do not prove source independence, and a named evaluator is not authenticated by this local application. A human reviewer remains responsible for checking sources, conflicts of interest, methods, counterevidence and protocol compliance.

The earliest validated record in the local database is displayed as the current earliest validated entry for that category. It is not a global historical priority claim unless the registry is complete, source coverage is adequate, and dates have been independently checked.

## Data model

- Model: developer, exact name/version, release date and model-card URL.
- Milestone: category, claim, status, criteria version, methodology, evaluator, evidence URLs, evaluation date and limitations.
- SQLite database stored locally at .ark-observatory/observatory.sqlite3 by default. Set ARK_OBSERVATORY_DB to change the path.

Do not store private prompts, credentials, personal data or restricted evaluation materials in this registry.

## Run

    pip install -e ".[dev]"
    streamlit run arkworld.py

Open **AGI Race Observatory** from the ARKWorld home page.

CLI:

    ark-observatory --help
    ark-observatory add-model --name "Example Model" --developer "Example Lab" --version "1.0"

The milestone command requires the generated model ID and evidence URLs; see ark-observatory add-milestone --help.

## Verification

    pytest -q tests/test_agi_observatory.py
    ruff check src/ark/agi_observatory.py tests/test_agi_observatory.py pages/9_AGI_Race_Observatory.py

Tests establish data validation and registry behavior only. They do not establish that any model has achieved AGI, ASI or RSI.

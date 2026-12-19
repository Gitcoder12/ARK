# ARK Research Pattern Analysis

## Purpose

The pattern analyzer connects researcher-curated, source-backed claims across research
domains. It is intended to expose cross-domain convergence, explicit contradictions,
hidden dependencies, replication links, extensions, unconnected claims, and unresolved
questions that deserve investigation.

It is deliberately conservative. It does not scrape the internet, infer author intent,
decide whether a paper is correct, or discover scientific contradictions from lexical
similarity. Researchers create bounded claims and explain typed relationships. ARK
validates provenance and organizes the resulting review candidates.

## Current implementation

Module: `src/ark/research/patterns.py`

- **Cross-domain convergence:** same researcher-assigned concept appears in claims from
  multiple domains. This is a lead for synthesis, not proof that findings agree.
- **Explicit contradiction candidate:** a researcher records a `contradicts` relation
  and supplies a rationale. The system does not manufacture the disagreement.
- **Hidden dependency candidate:** a researcher records a `depends_on` relation,
  making assumptions and trust boundaries inspectable.
- **Replication / extension:** explicit `replicates` and `extends` edges preserve the
  distinction between confirming evidence and follow-on work.
- **Unconnected claims:** claims with no relation are surfaced for review.
- **Unresolved questions:** claims marked `open_question` remain visible in the report.

Every claim must cite one or more source IDs from the supplied research catalog.
Unknown sources, duplicate IDs, invalid relation endpoints, self-links, duplicate edges,
and missing rationales are rejected.

## Minimal use

Start from the actual ARK research catalog so every claim is checked against known
paper IDs:

\`\`\`python
from pathlib import Path
from ark.research.patterns import ResearchPatternAnalyzer

catalog = Path("data/research_library.json")
analyzer = ResearchPatternAnalyzer.from_catalog_file(catalog)
print(f"Loaded {len(analyzer._source_ids)} attributed research sources")
\`\`\`

Then author bounded claims and explicit relations as shown below. The catalog loader
validates that paper IDs exist and are unique; it does not extract claims from titles or
rationales.

```python
from ark.research.patterns import (
    ResearchClaim, ResearchPatternAnalyzer, ResearchRelation,
)

analyzer = ResearchPatternAnalyzer({"paper-a", "paper-b"})
claims = [
    ResearchClaim(
        claim_id="interpretability-01",
        statement="A feature-level explanation is limited by the tested distribution.",
        concept="evaluation_scope",
        domain="interpretability",
        source_ids=("paper-a",),
        evidence_kind="research_summary",
        status="interpretation",
    ),
    ResearchClaim(
        claim_id="security-01",
        statement="The evaluated threat model excludes indirect tool-mediated inputs.",
        concept="evaluation_scope",
        domain="agent_security",
        source_ids=("paper-b",),
        evidence_kind="research_summary",
        status="interpretation",
    ),
]
relations = [
    ResearchRelation(
        source_claim="interpretability-01",
        target_claim="security-01",
        relation="depends_on",
        rationale="Both conclusions are bounded by the scope of their threat models.",
        reviewer="researcher",
    )
]
report = analyzer.analyze(claims, relations)
print(report.as_dict())
```

## Evidence and governance rules

1. Preserve complete author lists and original source links in the research catalog.
2. Attribute interpretations to the analyst; do not present them as author conclusions.
3. A relation is an annotation with rationale, not an objective fact.
4. Contradiction candidates require review of definitions, populations, methods,
   assumptions, and uncertainty before any synthesis is published.
5. A cross-domain match is a question to test, not evidence of a shared mechanism.
6. Keep negative results, minority findings, and unresolved questions.
7. Record experiments and artifacts in the research evidence ledger; a pattern report
   alone is not experimental validation.
8. Never convert this report into an alignment, safety, or interpretability certificate.

## Current limits and next validation work

This first module is a deterministic graph-analysis core. It does not yet ingest the
research-library JSON automatically, extract claims from papers, run causal inference,
rank claim credibility, or execute experiments. Those require separately validated
ingestion, review, and evaluation workflows. The module is useful now as a typed,
testable foundation for those workflows.


## Run the analyzer

Install ARK with its project dependencies, then run:

```bash
ark-patterns --catalog data/research_library.json --graph path/to/research_claims.json
```

The graph file is researcher-authored JSON with `claims` and optional `relations`
arrays. Each claim requires `claim_id`, `statement`, `concept`, `domain`,
`source_ids`, and `evidence_kind`; `status` defaults to `hypothesis`. Each
relation requires `source_claim`, `target_claim`, `relation`, and `rationale`.
Allowed relation types are `supports`, `contradicts`, `depends_on`, `extends`,
and `replicates`. Invalid input exits with status 2 and a concise error message.

Example graph:

```json
{
  "claims": [
    {
      "claim_id": "interpretability-scope-01",
      "statement": "The reported explanation is bounded by its tested distribution.",
      "concept": "evaluation_scope",
      "domain": "interpretability",
      "source_ids": ["concrete-problems-ai-safety"],
      "evidence_kind": "research_summary",
      "status": "interpretation"
    }
  ],
  "relations": []
}
```

This example is a schema illustration, not a claim extracted from the cited paper.

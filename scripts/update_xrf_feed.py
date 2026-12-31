#!/usr/bin/env python3
"""Refresh XRF, ARK's independent cross-disciplinary research feed.

Uses OpenAlex and Crossref discovery APIs with standard-library networking.
The feed is a candidate-discovery tool, not a peer-review or relevance oracle.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Make direct invocation (python scripts/update_xrf_feed.py) work from a
# source checkout without requiring an editable installation.
sys.path.insert(0, str(ROOT / "src"))

from ark.research.xrf.schema import XRF_CATEGORIES, XRF_SCHEMA_VERSION, validate_record
from ark.research.xrf.translation import assess_ark_relevance, classify_field

OUTPUT_JSON = ROOT / "data" / "research_feed_xrf.json"
OUTPUT_MD = ROOT / "docs" / "research-feed-xrf.md"
USER_AGENT = "ARK-XRF/1.0 (https://github.com/Gitcoder12/ARK)"
MAX_PER_QUERY = max(1, min(int(os.environ.get("ARK_XRF_MAX_PER_QUERY", "8")), 30))
MAX_TOTAL_PROVIDER_CALLS = max(
    1, min(int(os.environ.get("ARK_XRF_MAX_TOTAL_PROVIDER_CALLS", "36")), 48)
)
MAILTO = os.environ.get("CROSSREF_MAILTO", "")


def request_json(url: str) -> dict:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def safe_https_url(url: str, doi: str = "") -> str:
    if doi:
        return f"https://doi.org/{doi.lower().removeprefix('https://doi.org/')}"
    parsed = urllib.parse.urlsplit(url or "")
    if parsed.scheme == "https" and parsed.netloc:
        return url
    return ""


def openalex_records(field: str, term: str) -> list[dict]:
    params = {
        "search": term,
        "per-page": str(MAX_PER_QUERY),
        "sort": "publication_date:desc",
        "select": "id,doi,title,authorships,publication_date,primary_location,abstract_inverted_index,type",
    }
    data = request_json("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
    records = []
    for item in data.get("results", []):
        authors = [
            author.get("author", {}).get("display_name", "")
            for author in item.get("authorships", [])
            if author.get("author", {}).get("display_name")
        ]
        inverted = item.get("abstract_inverted_index") or {}
        positions = {
            position: word
            for word, offsets in inverted.items()
            for position in offsets
        }
        abstract = " ".join(positions[index] for index in sorted(positions))
        doi = (item.get("doi") or "").removeprefix("https://doi.org/")
        location = item.get("primary_location") or {}
        url = safe_https_url(location.get("landing_page_url", ""), doi)
        if not url:
            continue
        title = (item.get("title") or "").strip()
        if not title:
            continue
        actual_field = classify_field(title, abstract, field)
        records.append(make_record(
            title=title, authors=authors, abstract=abstract,
            published=item.get("publication_date") or "", url=url,
            source="OpenAlex", doi=doi, field=actual_field,
            source_type=item.get("type") or "",
        ))
    return records


def crossref_records(field: str, term: str) -> list[dict]:
    params = {
        "query.bibliographic": term,
        "rows": str(MAX_PER_QUERY),
        "sort": "published",
        "order": "desc",
    }
    if MAILTO:
        params["mailto"] = MAILTO
    data = request_json(
        "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    )
    records = []
    for item in data.get("message", {}).get("items", []):
        doi = (item.get("DOI") or "").lower()
        if not doi:
            continue
        title = (item.get("title") or [""])[0].strip()
        if not title:
            continue
        authors = [
            " ".join(part for part in (a.get("given", ""), a.get("family", "")) if part)
            for a in item.get("author", [])
        ]
        abstract = re.sub(r"<[^>]*>", " ", item.get("abstract") or "")
        date_parts = (
            item.get("published-online") or item.get("published-print")
            or item.get("published") or {}
        ).get("date-parts", [[]])[0]
        published = "-".join(
            str(part).zfill(2) if index else str(part)
            for index, part in enumerate(date_parts)
        )
        actual_field = classify_field(title, abstract, field)
        records.append(make_record(
            title=title, authors=authors, abstract=abstract,
            published=published, url=f"https://doi.org/{doi}",
            source="Crossref", doi=doi, field=actual_field,
            source_type=item.get("type") or "",
        ))
    return records


def make_record(*, title: str, authors: list[str], abstract: str,
                published: str, url: str, source: str, doi: str,
                field: str, source_type: str = "") -> dict:
    relevance = assess_ark_relevance(field, title, abstract)
    stable_id = doi or re.sub(r"\W+", "-", title.lower()).strip("-")
    return {
        "id": stable_id,
        "title": " ".join(title.split()),
        "authors": authors,
        "abstract": " ".join((abstract or "").split()),
        "published": published,
        "url": url,
        "doi": doi,
        "source": source,
        "source_type": source_type,
        "field": field,
        **relevance,
    }


def merge_record(records: dict[str, dict], record: dict) -> None:
    key = record["doi"].lower() or record["id"].lower()
    if key not in records:
        record["sources"] = [record["source"]]
        records[key] = record
        return
    existing = records[key]
    if record["source"] not in existing["sources"]:
        existing["sources"].append(record["source"])
    if not existing.get("abstract") and record.get("abstract"):
        existing["abstract"] = record["abstract"]
        existing.update(assess_ark_relevance(
            existing["field"], existing["title"], existing["abstract"]
        ))


def render_markdown(payload: dict) -> str:
    lines = [
        "# XRF — Cross-Disciplinary Research Feed", "",
        "An independent discovery stream for research outside AI/computer science "
        "that may yield testable mechanisms for ARK.", "",
        f"**Generated:** {payload['generated_at']}  ",
        f"**Records:** {len(payload['papers'])}  ",
        f"**Providers:** {', '.join(payload['sources']) or 'None'}", "",
        "> Discovery is not validation. Records may be preprints, incomplete metadata, "
        "or imperfect keyword matches. Verify the original publication and evidence "
        "before relying on a claim. Transfer hypotheses are proposals, not findings.", "",
    ]
    for field in XRF_CATEGORIES:
        papers = [paper for paper in payload["papers"] if paper["field"] == field]
        lines.extend([f"## {field.replace('_', ' ').title()}", ""])
        if not papers:
            lines.extend(["_No records in the latest successful refresh._", ""])
            continue
        for paper in papers:
            authors = ", ".join(paper["authors"][:5]) or "Not listed"
            if len(paper["authors"]) > 5:
                authors += ", et al."
            lines.extend([
                f"### [{paper['title']}]({paper['url']})", "",
                f"- **Authors:** {authors}",
                f"- **Date:** {paper['published'] or 'Unknown'}",
                f"- **DOI:** {paper['doi'] or 'Not listed'}",
                f"- **Provider(s):** {', '.join(paper.get('sources', [paper['source']]))}",
                f"- **Mechanism (abstract-derived):** {paper['mechanism'][:500]}",
                f"- **ARK transfer hypothesis:** {paper['transfer_hypothesis']}",
                f"- **Target stage:** {paper['target_stage']}",
                f"- **Proposed experiment:** {paper['proposed_experiment']}",
                f"- **Evidence status:** {paper['evidence_level']}",
                f"- **Implementation:** {paper['implementation_status']}", "",
            ])
    lines.extend([
        "## Interpretation and limitations", "",
        "- XRF is independent of the AI/CS research feed; its raw records are not merged with AIF.",
        "- Field classification is transparent keyword matching and can be wrong; review it.",
        "- ARK transfer hypotheses are generated prompts for human review, not evidence of transfer.",
        "- A DOI or Crossref/OpenAlex record does not by itself establish peer review or replication.",
        "- Provider failures are recorded. If all queries fail or return no records, previous outputs are preserved.",
        "- No discovered paper is executed or converted into code automatically.", "",
    ])
    return "\n".join(lines)


def main() -> int:
    collected: dict[str, dict] = {}
    errors: list[str] = []
    successful_sources: set[str] = set()
    providers = (("OpenAlex", openalex_records), ("Crossref", crossref_records))
    provider_calls = 0
    for field, terms in XRF_CATEGORIES.items():
        for term in terms:
            for source, fetcher in providers:
                if provider_calls >= MAX_TOTAL_PROVIDER_CALLS:
                    errors.append(
                        "Provider-call budget reached; remaining search terms were skipped."
                    )
                    break
                provider_calls += 1
                try:
                    for record in fetcher(field, term):
                        merge_record(collected, record)
                    successful_sources.add(source)
                except Exception as exc:  # provider failures must not erase prior results
                    errors.append(f"{source}/{field}/{term}: {type(exc).__name__}: {exc}")
                time.sleep(0.25)
            if provider_calls >= MAX_TOTAL_PROVIDER_CALLS:
                break
        if provider_calls >= MAX_TOTAL_PROVIDER_CALLS:
            break
    if not collected:
        print("XRF unchanged: no records retrieved; previous output preserved.")
        for error in errors:
            print(f"- {error}")
        return 1
    papers = sorted(
        collected.values(),
        key=lambda item: (item.get("published", ""), item["title"]),
        reverse=True,
    )
    invalid = [
        {"id": paper.get("id"), "errors": validate_record(paper)}
        for paper in papers if validate_record(paper)
    ]
    if invalid:
        raise ValueError(f"XRF validation failed: {invalid[:5]}")
    payload = {
        "schema_version": XRF_SCHEMA_VERSION,
        "feed": "XRF",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sources": sorted(successful_sources),
        "categories": list(XRF_CATEGORIES),
        "papers": papers,
        "errors": errors,
    }
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    OUTPUT_MD.write_text(render_markdown(payload), encoding="utf-8")
    print(
        f"Updated XRF with {len(papers)} unique records from "
        f"{', '.join(sorted(successful_sources))}."
    )
    if errors:
        print(f"Partial refresh: {len(errors)} provider queries failed; errors recorded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

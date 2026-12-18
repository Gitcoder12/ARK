"""Evidence registry for AGI, ASI and RSI milestone claims.

Stores provenance and human review decisions. It does not evaluate models,
verify websites, or autonomously certify any milestone.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import uuid
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

CATEGORIES = ("AGI", "ASI", "RSI")
STATUSES = ("claimed", "demonstrated", "independently_verified", "reproducible", "validated")
DEFAULT_DB = Path(os.environ.get("ARK_OBSERVATORY_DB", ".ark-observatory/observatory.sqlite3"))


def _connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS models (
            model_id TEXT PRIMARY KEY, name TEXT NOT NULL, developer TEXT NOT NULL,
            version TEXT NOT NULL, release_date TEXT, model_card_url TEXT,
            created_at TEXT NOT NULL, UNIQUE(name, developer, version)
        );
        CREATE TABLE IF NOT EXISTS milestones (
            milestone_id TEXT PRIMARY KEY,
            model_id TEXT NOT NULL REFERENCES models(model_id),
            category TEXT NOT NULL CHECK(category IN ('AGI', 'ASI', 'RSI')),
            claim TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN (
                'claimed', 'demonstrated', 'independently_verified',
                'reproducible', 'validated'
            )),
            criteria_version TEXT NOT NULL, methodology TEXT NOT NULL,
            evaluator TEXT NOT NULL, evidence_json TEXT NOT NULL,
            evaluation_date TEXT NOT NULL, limitations TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_milestones_category_status
            ON milestones(category, status, evaluation_date);
    """)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _required(value: str, field: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field} must not be empty")
    return cleaned


def _evidence(urls: list[str]) -> tuple[list[str], set[str]]:
    cleaned: list[str] = []
    domains: set[str] = set()
    for raw in urls:
        url = raw.strip()
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Evidence links must be complete HTTPS URLs")
        cleaned.append(url)
        domains.add(parsed.hostname.lower().removeprefix("www."))
    if not cleaned:
        raise ValueError("At least one evidence URL is required")
    return cleaned, domains


def register_model(
    db_path: str | Path, *, name: str, developer: str, version: str,
    release_date: str = "", model_card_url: str = "",
) -> dict[str, Any]:
    name = _required(name, "name")
    developer = _required(developer, "developer")
    version = _required(version, "version")
    if release_date:
        date.fromisoformat(release_date)
    if model_card_url:
        _evidence([model_card_url])
    model_id = str(uuid.uuid4())
    with closing(_connect(db_path)) as conn, conn:
        existing = conn.execute(
            "SELECT * FROM models WHERE name=? AND developer=? AND version=?",
            (name, developer, version),
        ).fetchone()
        if existing:
            return dict(existing)
        conn.execute(
            """INSERT INTO models
            (model_id, name, developer, version, release_date, model_card_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (model_id, name, developer, version, release_date or None,
             model_card_url or None, _now()),
        )
        row = conn.execute("SELECT * FROM models WHERE model_id=?", (model_id,)).fetchone()
    return dict(row)


def list_models(db_path: str | Path) -> list[dict[str, Any]]:
    with closing(_connect(db_path)) as conn:
        rows = conn.execute("SELECT * FROM models ORDER BY developer, name, version").fetchall()
    return [dict(row) for row in rows]


def record_milestone(
    db_path: str | Path, *, model_id: str, category: str, claim: str,
    status: str, criteria_version: str, methodology: str, evaluator: str,
    evidence_urls: list[str], evaluation_date: str = "", limitations: str = "",
) -> dict[str, Any]:
    if category not in CATEGORIES:
        raise ValueError(f"category must be one of {', '.join(CATEGORIES)}")
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    claim = _required(claim, "claim")
    criteria_version = _required(criteria_version, "criteria_version")
    methodology = _required(methodology, "methodology")
    evaluator = _required(evaluator, "evaluator")
    urls, domains = _evidence(evidence_urls)
    evaluated = evaluation_date or date.today().isoformat()
    date.fromisoformat(evaluated)

    # A validated label is an explicit human review decision. Multiple domains
    # are only a minimum provenance check; they do not prove source independence.
    if status == "validated":
        if len(domains) < 2:
            raise ValueError("Validated milestones require evidence from at least two distinct domains")
        if evaluator.lower() in {"self-reported", "model", "company"}:
            raise ValueError("Validated milestones require a named independent human reviewer")

    milestone_id = str(uuid.uuid4())
    with closing(_connect(db_path)) as conn, conn:
        if not conn.execute("SELECT 1 FROM models WHERE model_id=?", (model_id,)).fetchone():
            raise ValueError(f"Unknown model_id: {model_id}")
        conn.execute(
            """INSERT INTO milestones
            (milestone_id, model_id, category, claim, status, criteria_version,
             methodology, evaluator, evidence_json, evaluation_date, limitations, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (milestone_id, model_id, category, claim, status, criteria_version,
             methodology, evaluator, json.dumps(urls), evaluated, limitations.strip(), _now()),
        )
        row = conn.execute(
            "SELECT * FROM milestones WHERE milestone_id=?", (milestone_id,)
        ).fetchone()
    result = dict(row)
    result["evidence_urls"] = json.loads(result.pop("evidence_json"))
    return result


def list_milestones(db_path: str | Path, *, category: str | None = None) -> list[dict[str, Any]]:
    if category is not None and category not in CATEGORIES:
        raise ValueError(f"category must be one of {', '.join(CATEGORIES)}")
    query = """
        SELECT m.*, mo.name AS model_name, mo.developer, mo.version
        FROM milestones m JOIN models mo ON mo.model_id=m.model_id
    """
    params: tuple[Any, ...] = ()
    if category:
        query += " WHERE m.category=?"
        params = (category,)
    query += " ORDER BY m.evaluation_date DESC, m.created_at DESC"
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["evidence_urls"] = json.loads(item.pop("evidence_json"))
        results.append(item)
    return results


def first_validated(db_path: str | Path) -> dict[str, dict[str, Any] | None]:
    """Return the earliest human-validated record per category in this database."""
    result: dict[str, dict[str, Any] | None] = {category: None for category in CATEGORIES}
    with closing(_connect(db_path)) as conn:
        rows = conn.execute("""
            SELECT m.*, mo.name AS model_name, mo.developer, mo.version
            FROM milestones m JOIN models mo ON mo.model_id=m.model_id
            WHERE m.status='validated'
            ORDER BY m.evaluation_date ASC, m.created_at ASC
        """).fetchall()
    for row in rows:
        item = dict(row)
        item["evidence_urls"] = json.loads(item.pop("evidence_json"))
        if result[item["category"]] is None:
            result[item["category"]] = item
    return result


def render_report(db_path: str | Path) -> str:
    models = list_models(db_path)
    milestones = list_milestones(db_path)
    winners = first_validated(db_path)
    lines = [
        "# ARK AGI Race Observatory", "",
        "> Human-submitted evidence registry. Entries are not automatically verified.", "",
        "## Earliest validated records", "",
    ]
    for category, item in winners.items():
        if item is None:
            lines.append(f"- **{category}:** No validated milestone recorded.")
        else:
            lines.append(
                f"- **{category}:** {item['model_name']} ({item['developer']}, "
                f"{item['version']}) — evaluated {item['evaluation_date']}."
            )
    lines.extend(["", "## Registry summary", "", f"- Models: {len(models)}",
                  f"- Milestone records: {len(milestones)}", "", "## Milestones", ""])
    for item in milestones:
        lines.extend([
            f"### {item['category']} — {item['model_name']} ({item['version']})",
            f"- Developer: {item['developer']}",
            f"- Status: {item['status']}",
            f"- Evaluation date: {item['evaluation_date']}",
            f"- Claim: {item['claim']}",
            f"- Criteria: {item['criteria_version']}",
            f"- Methodology: {item['methodology']}",
            f"- Evaluator: {item['evaluator']}",
            f"- Evidence: {', '.join(item['evidence_urls'])}",
            f"- Limitations: {item['limitations'] or 'Not recorded'}", "",
        ])
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Track evidence for AGI, ASI and RSI milestones.")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")
    commands = parser.add_subparsers(dest="action", required=True)
    model = commands.add_parser("add-model", help="Register an exact model version")
    model.add_argument("--name", required=True)
    model.add_argument("--developer", required=True)
    model.add_argument("--version", required=True)
    model.add_argument("--release-date", default="")
    model.add_argument("--model-card-url", default="")
    milestone = commands.add_parser("add-milestone", help="Record an evidence-backed claim")
    milestone.add_argument("--model-id", required=True)
    milestone.add_argument("--category", required=True, choices=CATEGORIES)
    milestone.add_argument("--claim", required=True)
    milestone.add_argument("--status", required=True, choices=STATUSES)
    milestone.add_argument("--criteria-version", required=True)
    milestone.add_argument("--methodology", required=True)
    milestone.add_argument("--evaluator", required=True)
    milestone.add_argument("--evidence-url", action="append", required=True)
    milestone.add_argument("--evaluation-date", default="")
    milestone.add_argument("--limitations", default="")
    listing = commands.add_parser("list", help="List milestone records")
    listing.add_argument("--category", choices=CATEGORIES)
    report = commands.add_parser("report", help="Write a Markdown observatory report")
    report.add_argument("--out", default="AGI_RACE_REPORT.md")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.action == "add-model":
            item = register_model(
                args.db, name=args.name, developer=args.developer, version=args.version,
                release_date=args.release_date, model_card_url=args.model_card_url,
            )
            print(json.dumps(item, indent=2))
        elif args.action == "add-milestone":
            item = record_milestone(
                args.db, model_id=args.model_id, category=args.category, claim=args.claim,
                status=args.status, criteria_version=args.criteria_version,
                methodology=args.methodology, evaluator=args.evaluator,
                evidence_urls=args.evidence_url, evaluation_date=args.evaluation_date,
                limitations=args.limitations,
            )
            print(json.dumps(item, indent=2))
        elif args.action == "list":
            print(json.dumps(list_milestones(args.db, category=args.category), indent=2))
        elif args.action == "report":
            Path(args.out).write_text(render_report(args.db), encoding="utf-8")
            print(f"Wrote {args.out}")
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(f"ark-observatory: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

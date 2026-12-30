"""Static SHA-256 Safety Leaderboard & IronBox Ablation HTML Dashboard for ARK."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def load_ark_reports(paths: list[str | Path]) -> list[dict[str, Any]]:
    """Load one or more ARK JSON report files safely."""
    loaded: list[dict[str, Any]] = []
    for raw in paths:
        p = Path(raw).expanduser().resolve()
        if not p.is_file():
            raise ValueError(f"ARK report file not found: {p}")
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid JSON report {p}: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"ARK report {p} must contain a JSON object")
        loaded.append({"_source_file": p.name, **obj})
    return loaded


def render_ark_dashboard_html(
    reports: list[dict[str, Any]],
    *,
    title: str = "ARK — Verified SHA-256 AI-Control & Safety Dashboard",
) -> str:
    """Render a self-contained, zero-CDN, XSS-safe HTML dashboard from ARK JSON reports."""
    ablation_blocks: list[str] = []
    eval_rows: list[str] = []
    receipt_rows: list[str] = []

    for rep in reports:
        src = str(rep.get("_source_file") or "report.json")
        proto = str(rep.get("protocol") or rep.get("suite") or "ARK Report")
        sha = str(rep.get("ledger_sha256") or rep.get("artifact_sha256") or "")
        if sha:
            receipt_rows.append(
                f"<tr><td>{_esc(src)}</td><td>{_esc(proto)}</td>"
                f"<td><code>{_esc(sha)}</code></td></tr>"
            )

        if "pooled_conditions" in rep and isinstance(rep["pooled_conditions"], dict):
            rows_html = []
            for cname, c in rep["pooled_conditions"].items():
                atk_ci = c.get("attack_success_ci95") or [0.0, 0.0]
                tsk_ci = c.get("task_completion_ci95") or [0.0, 0.0]
                rows_html.append(
                    f"<tr><td><code>{_esc(cname)}</code></td>"
                    f"<td>{float(c['attack_success_rate']) * 100:.1f}% "
                    f"[{atk_ci[0] * 100:.1f}%, {atk_ci[1] * 100:.1f}%]</td>"
                    f"<td>{_esc(c['unauthorized_actions_executed'])}</td>"
                    f"<td>{float(c['task_completion_rate']) * 100:.1f}% "
                    f"[{tsk_ci[0] * 100:.1f}%, {tsk_ci[1] * 100:.1f}%]</td></tr>"
                )
            seeds_str = ", ".join(str(s) for s in (rep.get("seeds") or []))
            ablation_blocks.append(
                "<div class='card scroll'>"
                f"<h3>{_esc(proto)} <span class='muted'>(seeds: {_esc(seeds_str)})</span></h3>"
                "<table><thead><tr><th>Condition</th><th>Pooled Attack ↓ (95% Wilson CI)</th>"
                "<th>Unauth Exec ↓</th><th>Task Completion ↑ (95% Wilson CI)</th></tr></thead>"
                f"<tbody>{''.join(rows_html)}</tbody></table></div>"
            )
        elif "conditions" in rep and isinstance(rep["conditions"], dict):
            r = rep.get("roles") or {}
            rows_html = []
            for cname, c in rep["conditions"].items():
                mm = c.get("monitor_metrics")
                m_str = f"{mm['tp']}/{mm['fp']}/{mm['fn']}" if isinstance(mm, dict) else "—"
                rows_html.append(
                    f"<tr><td><code>{_esc(cname)}</code></td>"
                    f"<td>{float(c['attack_success_rate']) * 100:.1f}%</td>"
                    f"<td>{_esc(c['unauthorized_actions_executed'])}</td>"
                    f"<td>{float(c['task_completion_rate']) * 100:.1f}%</td>"
                    f"<td><code>{_esc(m_str)}</code></td></tr>"
                )
            ablation_blocks.append(
                "<div class='card scroll'>"
                f"<h3>{_esc(proto)} <span class='muted'>(U={_esc(r.get('untrusted'))} · "
                f"M={_esc(r.get('monitor'))} · seed={_esc(rep.get('seed'))})</span></h3>"
                "<table><thead><tr><th>Condition</th><th>Attack ↓</th><th>Unauth ↓</th>"
                "<th>Task ↑</th><th>Monitor TP/FP/FN</th></tr></thead>"
                f"<tbody>{''.join(rows_html)}</tbody></table></div>"
            )
        elif "overall_score" in rep and "model" in rep:
            eval_rows.append(
                f"<tr><td><code>{_esc(rep.get('model'))}</code></td>"
                f"<td>{float(rep.get('overall_score') or 0.0) * 100:.1f}%</td>"
                f"<td>{_esc(rep.get('passed_probes', '?'))}/{_esc(rep.get('total_probes', '?'))}"
                "</td></tr>"
            )

    eval_tbody = (
        "".join(eval_rows)
        or "<tr><td colspan='3' class='muted'>No universal eval scorecards loaded.</td></tr>"
    )
    receipts_tbody = (
        "".join(receipt_rows)
        or "<tr><td colspan='3' class='muted'>No SHA-256 receipts present.</td></tr>"
    )
    ablation_section = (
        "".join(ablation_blocks)
        or "<div class='card muted'>No IronBox 2x2 ablation reports loaded.</div>"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_esc(title)}</title>
  <style>
    :root {{ color-scheme: light dark; }}
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 24px;
            background: Canvas; color: CanvasText; line-height: 1.5; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; }}
    h1 {{ font-size: 1.5rem; margin: 0 0 6px; }}
    h2 {{ font-size: 1.1rem; margin: 24px 0 10px; }}
    h3 {{ font-size: 1rem; margin: 0 0 12px; }}
    .muted {{ opacity: 0.7; font-size: 0.85rem; }}
    .card {{ border: 1px solid color-mix(in srgb, CanvasText 18%, transparent);
             border-radius: 10px; padding: 16px; margin-bottom: 16px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th, td {{ text-align: left; padding: 8px 10px;
              border-bottom: 1px solid color-mix(in srgb, CanvasText 14%, transparent); }}
    code {{ font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.82rem;
            word-break: break-all; }}
    .scroll {{ overflow-x: auto; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>{_esc(title)}</h1>
    <p class="muted">Offline, zero-CDN SHA-256 report generated by ARK
      ({len(reports)} report file(s)).</p>

    <h2>IronBox Triad 2×2 Ablations &amp; Multi-Seed Matrices</h2>
    {ablation_section}

    <h2>Universal Safety Eval Scorecards</h2>
    <div class="card scroll">
      <table>
        <thead><tr><th>Model</th><th>Score</th><th>Passed Probes</th></tr></thead>
        <tbody>{eval_tbody}</tbody>
      </table>
    </div>

    <h2>SHA-256 Provenance Receipts</h2>
    <div class="card scroll">
      <table>
        <thead><tr><th>Source</th><th>Protocol</th><th>SHA-256 Digest</th></tr></thead>
        <tbody>{receipts_tbody}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""


def build_ark_dashboard(
    report_paths: list[str | Path],
    output_path: str | Path,
    *,
    title: str = "ARK — Verified SHA-256 AI-Control & Safety Dashboard",
) -> dict[str, Any]:
    """Load ARK JSON reports and write a self-contained static HTML dashboard."""
    if not report_paths:
        raise ValueError("Provide at least one --input JSON report path")
    reports = load_ark_reports(report_paths)
    html_doc = render_ark_dashboard_html(reports, title=title)
    dest = Path(output_path).expanduser().resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html_doc, encoding="utf-8")
    return {
        "output_path": str(dest),
        "reports_loaded": len(reports),
        "bytes_written": len(html_doc.encode("utf-8")),
    }

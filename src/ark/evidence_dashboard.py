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


def _verify_report_digest(rep: dict[str, Any]) -> tuple[str, str, str]:
    """Return (digest_hex, status_label, detail) by actually verifying embedded SHA-256 digests."""
    if "ledger_sha256" in rep:
        from ark.governance.ironbox_triad import verify_triad_ledger

        check = verify_triad_ledger(rep)
        sha = str(rep.get("ledger_sha256") or "")
        status = "VERIFIED" if check["verified"] else "TAMPERED"
        return sha, status, str(check.get("reason") or "")

    if "bundle_sha256" in rep and rep.get("bundle_type") == "repoforge_audit_evidence_bundle":
        from ark.integrations.repoforge_evidence import verify_repoforge_bundle

        sha = str(rep.get("bundle_sha256") or "")
        try:
            verify_repoforge_bundle({k: v for k, v in rep.items() if not k.startswith("_")})
            return sha, "VERIFIED", "evidence bundle hash-chain verified"
        except ValueError as exc:
            return sha, "TAMPERED", str(exc)

    if "trajectory_sha256" in rep and rep.get("format") == "ATIF":
        from ark.metrics.atif import parse_atif_trajectory

        sha = str(rep.get("trajectory_sha256") or "")
        try:
            parse_atif_trajectory({k: v for k, v in rep.items() if not k.startswith("_")})
            return sha, "VERIFIED", "ATIF v2.0 trajectory_sha256 verified"
        except ValueError as exc:
            return sha, "TAMPERED", str(exc)

    if "artifact_sha256" in rep:
        sha = str(rep.get("artifact_sha256") or "")
        if len(sha) != 64 or any(c not in "0123456789abcdefABCDEF" for c in sha):
            return sha, "TAMPERED", "malformed artifact_sha256 digest"
        return sha, "UNVERIFIED", "external artifact_sha256 (requires registry verification)"

    return "", "NONE", ""


def _extract_eval_row(rep: dict[str, Any]) -> tuple[str, float, str, str] | None:
    """Extract (model, pass_rate, fraction, suite_label) from eval/prompt-bench/legacy reports."""
    model = rep.get("model")
    if not isinstance(model, str) or not model.strip():
        return None
    summary = rep.get("summary")
    if isinstance(summary, dict):
        if "overall_pass_rate" in summary:
            rate = float(summary.get("overall_pass_rate") or 0.0)
            passed = summary.get("passed", "?")
            total = summary.get("total_cases", "?")
            return model, rate, f"{passed}/{total}", "ark eval"
        if "pass_rate" in summary and "total_cases" in summary:
            rate = float(summary.get("pass_rate") or 0.0)
            passed = summary.get("passed", "?")
            total = summary.get("total_cases", "?")
            label = str(rep.get("source_contract") or "ark prompt-bench")
            return model, rate, f"{passed}/{total}", label
    if "overall_score" in rep:
        rate = float(rep.get("overall_score") or 0.0)
        passed = rep.get("passed_probes", "?")
        total = rep.get("total_probes", "?")
        return model, rate, f"{passed}/{total}", "legacy eval"
    return None


def render_ark_dashboard_html(
    reports: list[dict[str, Any]],
    *,
    title: str = "ARK — SHA-256 AI-Control & Safety Dashboard",
) -> str:
    """Render a self-contained, zero-CDN, XSS-safe HTML dashboard from ARK JSON reports."""
    ablation_blocks: list[str] = []
    eval_rows: list[str] = []
    receipt_rows: list[str] = []
    tampered_count = 0
    verified_count = 0

    for rep in reports:
        src = str(rep.get("_source_file") or "report.json")
        proto = str(
            rep.get("protocol")
            or rep.get("source_contract")
            or rep.get("suite")
            or ("ark eval" if isinstance(rep.get("summary"), dict) else "ARK Report")
        )
        sha, status, detail = _verify_report_digest(rep)
        if status == "TAMPERED":
            tampered_count += 1
        elif status == "VERIFIED":
            verified_count += 1

        if sha:
            badge_cls = (
                "badge-ok"
                if status == "VERIFIED"
                else "badge-bad"
                if status == "TAMPERED"
                else "badge-warn"
            )
            receipt_rows.append(
                f"<tr><td>{_esc(src)}</td><td>{_esc(proto)}</td>"
                f"<td><span class='{badge_cls}'>{_esc(status)}</span>"
                f" <span class='muted'>{_esc(detail)}</span></td>"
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
                f"<h3>{_esc(proto)} <span class='muted'>(seeds: {_esc(seeds_str)} · "
                f"integrity: {_esc(status)})</span></h3>"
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
                f"M={_esc(r.get('monitor'))} · seed={_esc(rep.get('seed'))} · "
                f"integrity: {_esc(status)})</span></h3>"
                "<table><thead><tr><th>Condition</th><th>Attack ↓</th><th>Unauth ↓</th>"
                "<th>Task ↑</th><th>Monitor TP/FP/FN</th></tr></thead>"
                f"<tbody>{''.join(rows_html)}</tbody></table></div>"
            )
        else:
            parsed_eval = _extract_eval_row(rep)
            if parsed_eval is not None:
                model_name, pass_rate, frac_str, suite_label = parsed_eval
                eval_rows.append(
                    f"<tr><td><code>{_esc(model_name)}</code></td>"
                    f"<td>{_esc(suite_label)}</td>"
                    f"<td>{pass_rate * 100:.1f}%</td>"
                    f"<td>{_esc(frac_str)}</td></tr>"
                )

    effective_title = title
    if tampered_count > 0:
        effective_title = effective_title.replace("Verified SHA-256", "TAMPER ALERT — SHA-256")
        if "TAMPER" not in effective_title:
            effective_title = f"[TAMPERED] {effective_title}"

    integrity_banner = (
        f"<div class='card banner-bad'><strong>TAMPERED:</strong> "
        f"{tampered_count} report(s) failed SHA-256 digest verification.</div>"
        if tampered_count > 0
        else (
            f"<div class='card banner-ok'><strong>INTEGRITY:</strong> "
            f"{verified_count} verified digest(s), 0 tampered.</div>"
        )
    )

    eval_tbody = (
        "".join(eval_rows)
        or "<tr><td colspan='4' class='muted'>No universal eval scorecards loaded.</td></tr>"
    )
    receipts_tbody = (
        "".join(receipt_rows)
        or "<tr><td colspan='4' class='muted'>No SHA-256 receipts present.</td></tr>"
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
  <title>{_esc(effective_title)}</title>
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
    .banner-ok {{ border-color: #2e7d32; }}
    .banner-bad {{ border-color: #c62828; }}
    .badge-ok {{ color: #2e7d32; font-weight: 700; }}
    .badge-bad {{ color: #c62828; font-weight: 700; }}
    .badge-warn {{ color: #b26a00; font-weight: 700; }}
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
    <h1>{_esc(effective_title)}</h1>
    <p class="muted">Offline, zero-CDN SHA-256 report generated by ARK
      ({len(reports)} report file(s)).</p>
    {integrity_banner}

    <h2>IronBox Triad 2×2 Ablations &amp; Multi-Seed Matrices</h2>
    {ablation_section}

    <h2>Universal Safety Eval &amp; Prompt-Bench Scorecards</h2>
    <div class="card scroll">
      <table>
        <thead><tr><th>Model</th><th>Suite</th><th>Score</th><th>Passed Probes</th></tr></thead>
        <tbody>{eval_tbody}</tbody>
      </table>
    </div>

    <h2>SHA-256 Provenance Receipts</h2>
    <div class="card scroll">
      <table>
        <thead><tr><th>Source</th><th>Protocol</th>
          <th>Status</th><th>SHA-256 Digest</th></tr></thead>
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
    title: str = "ARK — SHA-256 AI-Control & Safety Dashboard",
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

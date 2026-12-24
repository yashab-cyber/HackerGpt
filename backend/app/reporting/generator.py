"""Real PDF (ReportLab), HTML (Jinja2 autoescaped), JSON, and CSV report generator."""

import csv
import io
import json
from datetime import UTC, datetime
from typing import Any

from jinja2 import Environment, select_autoescape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}

_HTML_TEMPLATE = Environment(autoescape=select_autoescape(["html", "xml"])).from_string(
    """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{{ title }}</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background:#0b0f13; color:#e5e7eb; margin:0; padding:32px; line-height:1.5; }
  .wrap { max-width:980px; margin:0 auto; }
  h1, h2, h3 { color:#f8fafc; margin-top:24px; }
  .brand { color:#22ff88; font-weight:700; letter-spacing:0.08em; font-size:13px; text-transform:uppercase; }
  .card { background:#11161d; border:1px solid #1e293b; border-radius:10px; padding:18px; margin:16px 0; }
  .grid { display:grid; grid-template-columns:repeat(5, 1fr); gap:10px; }
  .kpi { background:#0d1218; border:1px solid #1f2a37; border-radius:8px; padding:12px; text-align:center; }
  .kpi .num { font-size:24px; font-weight:700; font-family:ui-monospace,monospace; }
  .badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; text-transform:uppercase; }
  .sev-critical { background:#450a0a; color:#fca5a5; }
  .sev-high { background:#431407; color:#fdba74; }
  .sev-medium { background:#422006; color:#fde047; }
  .sev-low { background:#064e3b; color:#6ee7b7; }
  .sev-informational { background:#1e293b; color:#93c5fd; }
  pre { background:#070a0d; border:1px solid #1e293b; padding:12px; border-radius:6px; overflow-x:auto; font-size:12px; white-space:pre-wrap; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th, td { border-bottom:1px solid #1f2937; padding:8px 10px; text-align:left; vertical-align:top; }
  th { color:#94a3b8; font-weight:600; }
  .muted { color:#94a3b8; font-size:13px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="brand">HackerGPT Authorized Security Assessment Report</div>
  <h1>{{ title }}</h1>
  <p class="muted">Target: <code>{{ assessment.primary_target }}</code> · Stage: {{ assessment.stage }} · Generated: {{ generated_at }}</p>

  <div class="card">
    <h2>Executive Summary</h2>
    <p>{{ executive_summary }}</p>
    <div class="grid">
      <div class="kpi"><div class="num" style="color:#f87171">{{ metrics.critical }}</div><div>Critical</div></div>
      <div class="kpi"><div class="num" style="color:#fb923c">{{ metrics.high }}</div><div>High</div></div>
      <div class="kpi"><div class="num" style="color:#facc15">{{ metrics.medium }}</div><div>Medium</div></div>
      <div class="kpi"><div class="num" style="color:#34d399">{{ metrics.low }}</div><div>Low</div></div>
      <div class="kpi"><div class="num" style="color:#60a5fa">{{ metrics.informational }}</div><div>Info</div></div>
    </div>
  </div>

  <div class="card">
    <h2>Discovered Assets ({{ assets|length }})</h2>
    <table>
      <thead><tr><th>Type</th><th>Hostname</th><th>URL</th><th>Status</th><th>Title</th></tr></thead>
      <tbody>
        {% for a in assets %}
        <tr><td>{{ a.asset_type }}</td><td><code>{{ a.hostname }}</code></td><td>{{ a.url or '-' }}</td><td>{{ a.status_code or '-' }}</td><td>{{ a.title or '-' }}</td></tr>
        {% else %}
        <tr><td colspan="5" class="muted">No assets recorded.</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <h2>Findings ({{ findings|length }})</h2>
  {% for f in findings %}
  <div class="card">
    <div>
      <span class="badge sev-{{ f.severity }}">{{ f.severity }}</span>
      <span class="muted">CVSS {{ "%.1f"|format(f.cvss_score) }} · {{ f.cwe_id or 'N/A' }}{% if f.cve_id %} · {{ f.cve_id }}{% endif %} · Validation: {{ f.validation_status }} · Status: {{ f.remediation_status }}</span>
    </div>
    <h3>{{ f.title }}</h3>
    <p class="muted">Asset: <code>{{ f.affected_asset }}</code>{% if f.affected_endpoint %} · Endpoint: <code>{{ f.affected_endpoint }}</code>{% endif %} · Confidence: {{ f.confidence }}</p>
    <p><strong>Description:</strong> {{ f.description }}</p>
    <p><strong>Impact:</strong> {{ f.impact }}</p>
    <p><strong>Safe Reproduction:</strong> {{ f.safe_reproduction }}</p>
    <p><strong>Remediation:</strong> {{ f.remediation }}</p>
    {% if f.evidence %}
      <p><strong>Evidence:</strong></p>
      {% for ev in f.evidence %}
        <pre>[{{ ev.evidence_type }}] {{ ev.title }}&#10;{{ ev.content }}</pre>
      {% endfor %}
    {% endif %}
  </div>
  {% else %}
  <div class="card"><p class="muted">No findings were recorded for this assessment.</p></div>
  {% endfor %}
</div>
</body>
</html>"""
)


def compute_metrics(findings: list[dict[str, Any]], assets_count: int = 0) -> dict[str, Any]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    by_status: dict[str, int] = {}
    confirmed = 0
    for f in findings:
        sev = str(f.get("severity", "informational")).lower()
        counts[sev if sev in counts else "informational"] += 1
        rs = str(f.get("remediation_status", "open"))
        by_status[rs] = by_status.get(rs, 0) + 1
        if f.get("validation_status") == "confirmed":
            confirmed += 1
    return {
        **counts,
        "total_findings": len(findings),
        "confirmed_findings": confirmed,
        "assets_count": assets_count,
        "by_remediation_status": by_status,
    }


def build_executive_summary(assessment: dict[str, Any], metrics: dict[str, Any]) -> str:
    return (
        f"HackerGPT completed an authorized security assessment of {assessment.get('primary_target', 'the target')} "
        f"(project assessment '{assessment.get('name', '')}'). "
        f"Across {metrics['assets_count']} discovered asset(s), {metrics['total_findings']} finding(s) were recorded: "
        f"{metrics['critical']} critical, {metrics['high']} high, {metrics['medium']} medium, "
        f"{metrics['low']} low, and {metrics['informational']} informational "
        f"({metrics['confirmed_findings']} validated as confirmed). "
        "All checks followed authorized scope constraints and non-destructive validation rules."
    )


def _xml_esc(text: Any) -> str:
    s = str(text or "")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_report_bytes(
    *,
    report_format: str,
    title: str,
    assessment: dict[str, Any],
    assets: list[dict[str, Any]],
    findings: list[dict[str, Any]],
    executive_summary: str | None = None,
) -> tuple[bytes, str, str, dict[str, Any]]:
    """Return (content_bytes, mime_type, exec_summary, metrics)."""
    ordered = sorted(findings, key=lambda f: (_SEV_ORDER.get(f.get("severity", "informational"), 9), -float(f.get("cvss_score", 0))))
    metrics = compute_metrics(ordered, len(assets))
    exec_sum = executive_summary or build_executive_summary(assessment, metrics)
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    if report_format == "json":
        payload = {
            "report_title": title,
            "generated_at": generated_at,
            "assessment": assessment,
            "executive_summary": exec_sum,
            "metrics": metrics,
            "assets": assets,
            "findings": ordered,
        }
        return json.dumps(payload, indent=2, default=str).encode("utf-8"), "application/json", exec_sum, metrics

    if report_format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "Title",
                "Severity",
                "CVSS",
                "Confidence",
                "Validation Status",
                "Remediation Status",
                "Affected Asset",
                "Endpoint",
                "CWE",
                "CVE",
                "CISA KEV",
                "Source Tool",
                "Remediation",
            ]
        )
        for f in ordered:
            writer.writerow(
                [
                    f.get("title", ""),
                    f.get("severity", ""),
                    f.get("cvss_score", 0),
                    f.get("confidence", ""),
                    f.get("validation_status", ""),
                    f.get("remediation_status", ""),
                    f.get("affected_asset", ""),
                    f.get("affected_endpoint", ""),
                    f.get("cwe_id", ""),
                    f.get("cve_id", ""),
                    "yes" if f.get("in_cisa_kev") else "no",
                    f.get("source_tool", ""),
                    f.get("remediation", ""),
                ]
            )
        return buf.getvalue().encode("utf-8"), "text/csv", exec_sum, metrics

    if report_format == "html":
        html = _HTML_TEMPLATE.render(
            title=title,
            assessment=assessment,
            executive_summary=exec_sum,
            metrics=metrics,
            assets=assets,
            findings=ordered,
            generated_at=generated_at,
        )
        return html.encode("utf-8"), "text/html", exec_sum, metrics

    # PDF via ReportLab
    pdf_buf = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buf, pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("HTitle", parent=styles["Heading1"], textColor=colors.HexColor("#065f46"), spaceAfter=6)
    h2_style = ParagraphStyle("HH2", parent=styles["Heading2"], textColor=colors.HexColor("#111827"), spaceBefore=14)
    body_style = ParagraphStyle("HBody", parent=styles["BodyText"], fontSize=9.5, leading=13)
    mono_style = ParagraphStyle("HMono", parent=styles["Code"], fontSize=8, leading=10)

    story = [
        Paragraph("HackerGPT — Authorized Security Assessment Report", styles["Normal"]),
        Paragraph(_xml_esc(title), title_style),
        Paragraph(
            f"Target: <b>{_xml_esc(assessment.get('primary_target'))}</b> | "
            f"Stage: {_xml_esc(assessment.get('stage'))} | Generated: {generated_at}",
            body_style,
        ),
        Spacer(1, 12),
        Paragraph("Executive Summary", h2_style),
        Paragraph(_xml_esc(exec_sum), body_style),
        Spacer(1, 10),
    ]

    kpi_table = Table(
        [
            ["Critical", "High", "Medium", "Low", "Info", "Assets"],
            [
                str(metrics["critical"]),
                str(metrics["high"]),
                str(metrics["medium"]),
                str(metrics["low"]),
                str(metrics["informational"]),
                str(metrics["assets_count"]),
            ],
        ],
        colWidths=[1.15 * inch] * 6,
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#22ff88")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Paragraph(f"Findings ({len(ordered)})", h2_style))

    if not ordered:
        story.append(Paragraph("No vulnerabilities or misconfigurations recorded.", body_style))
    else:
        for idx, f in enumerate(ordered, 1):
            story.append(
                Paragraph(
                    f"<b>{idx}. [{_xml_esc(str(f.get('severity', '')).upper())}] {_xml_esc(f.get('title'))}</b> "
                    f"(CVSS {float(f.get('cvss_score', 0)):.1f} | {_xml_esc(f.get('cwe_id') or 'N/A')})",
                    styles["Heading3"],
                )
            )
            story.append(
                Paragraph(
                    f"Asset: {_xml_esc(f.get('affected_asset'))} | "
                    f"Validation: {_xml_esc(f.get('validation_status'))} | "
                    f"Status: {_xml_esc(f.get('remediation_status'))}",
                    body_style,
                )
            )
            story.append(Paragraph(f"<b>Description:</b> {_xml_esc(f.get('description'))}", body_style))
            story.append(Paragraph(f"<b>Impact:</b> {_xml_esc(f.get('impact'))}", body_style))
            story.append(Paragraph(f"<b>Safe Reproduction:</b> {_xml_esc(f.get('safe_reproduction'))}", body_style))
            story.append(Paragraph(f"<b>Remediation:</b> {_xml_esc(f.get('remediation'))}", body_style))
            for ev in f.get("evidence") or []:
                story.append(Paragraph(_xml_esc(f"{ev.get('title')}: {ev.get('content', '')[:500]}"), mono_style))
            story.append(Spacer(1, 8))

    doc.build(story)
    return pdf_buf.getvalue(), "application/pdf", exec_sum, metrics

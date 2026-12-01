"""Inline real-data SVG chart builders for interactive Streamlit previews and exported PyMuPDF PDFs."""

from __future__ import annotations

import html
from typing import Dict, List

from database.models import ChronologyEvent, DocumentAnalysisResult, PropertyEvidenceRiskIndex


def _esc(v: str) -> str:
    return html.escape(v or "")


def build_risk_bar_svg(risk_index: PropertyEvidenceRiskIndex) -> str:
    """Vector bar chart of the 5 Property Evidence Risk Index category scores (0-100)."""
    cats = list(risk_index.category_scores.items())
    w, h = 520, max(165, 36 + len(cats) * 28)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#F8FAFC" rx="6" stroke="#D6DEE6"/>',
        f'<text x="14" y="22" font-size="12" font-weight="bold" fill="#142D4E">Evidence Risk Domain Profile ({_esc(risk_index.risk_band)})</text>',
    ]
    for i, (cat, score) in enumerate(cats):
        y = 38 + i * 28
        bar_w = int(max(4.0, (score / 100.0) * 250.0))
        color = "#C93B3B" if score >= 60 else ("#C97A16" if score >= 35 else "#237A57")
        band_lbl = "High" if score >= 60 else ("Moderate" if score >= 35 else "Clear")
        lines.append(f'<text x="14" y="{y + 13}" font-size="10" fill="#1E293B">{_esc(cat[:30])}</text>')
        lines.append(f'<rect x="200" y="{y + 2}" width="250" height="14" fill="#E2E8F0" rx="3"/>')
        lines.append(f'<rect x="200" y="{y + 2}" width="{bar_w}" height="14" fill="{color}" rx="3"/>')
        lines.append(f'<text x="460" y="{y + 13}" font-size="10" font-weight="bold" fill="#142D4E">{band_lbl}</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_doc_coverage_svg(docs: List[DocumentAnalysisResult]) -> str:
    """Vector stacked extraction & confidence summary SVG strictly from analyzed docs."""
    w, h = 520, max(130, 42 + len(docs) * 28)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#F8FAFC" rx="6" stroke="#D6DEE6"/>',
        '<text x="14" y="22" font-size="12" font-weight="bold" fill="#142D4E">Document Coverage &amp; Extraction Telemetry</text>',
    ]
    for i, d in enumerate(docs[:8]):
        y = 38 + i * 26
        conf = round(sum(p.mean_ocr_confidence for p in d.pages) / max(1, len(d.pages)), 0)
        bar_w = int(max(4.0, (conf / 100.0) * 180.0))
        lines.append(f'<text x="14" y="{y + 12}" font-size="9.5" fill="#1E293B">{_esc(d.filename[:24])}</text>')
        lines.append(f'<rect x="180" y="{y + 2}" width="{bar_w}" height="12" fill="#142D4E" rx="3"/>')
        lines.append(
            f'<text x="372" y="{y + 12}" font-size="9" fill="#237A57">Conf {conf:.0f}% | Ent {len(d.entities)} | Sy {len(d.survey_numbers)}</text>'
        )
    lines.append("</svg>")
    return "\n".join(lines)


def build_timeline_svg(events: List[ChronologyEvent]) -> str:
    """Vector horizontal transaction timeline with distinguished date roles."""
    shown = events[:6]
    w, h = 520, max(120, 44 + len(shown) * 26)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#F8FAFC" rx="6" stroke="#D6DEE6"/>',
        '<text x="14" y="22" font-size="12" font-weight="bold" fill="#142D4E">Ownership &amp; Record Timeline (Distinguished Date Roles)</text>',
        f'<line x1="28" y1="36" x2="28" y2="{h - 14}" stroke="#237A57" stroke-width="2"/>',
    ]
    for i, ev in enumerate(shown):
        y = 44 + i * 25
        lines.append(f'<circle cx="28" cy="{y}" r="4.5" fill="#142D4E"/>')
        label = f"{ev.event_date} [{ev.date_role}] — {ev.event_type} ({ev.document_name[:22]})"
        lines.append(f'<text x="42" y="{y + 4}" font-size="9.5" fill="#1E293B">{_esc(label)}</text>')
    lines.append("</svg>")
    return "\n".join(lines)

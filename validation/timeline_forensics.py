"""Chronological Ownership Timeline, Execution-to-Registration Timestamp Delay & Visual SVG Lineage Engine."""

from __future__ import annotations

import html as _html
from datetime import datetime
from typing import Any, Dict, List, Optional

from database.models import DocumentAnalysisResult
from nlp.date_extractor import parse_date_safe
from validation.chronology_builder import build_chronology


def _entity_first(doc: DocumentAnalysisResult, role: str) -> str:
    for e in doc.entities:
        if e.entity_type == role:
            val = (e.corrected_value or e.original_value or "").strip()
            if val:
                return val
    return ""


def _parse_dt(raw: str) -> Optional[datetime]:
    parsed = parse_date_safe(raw)
    if parsed is None:
        return None
    if isinstance(parsed, datetime):
        return parsed
    if hasattr(parsed, "year") and hasattr(parsed, "month") and hasattr(parsed, "day"):
        return datetime(parsed.year, parsed.month, parsed.day)
    try:
        return datetime.strptime(str(parsed)[:10], "%Y-%m-%d")
    except ValueError:
        return None


def analyze_timeline_and_timestamps(docs: List[DocumentAnalysisResult]) -> Dict[str, Any]:
    """Build chronological milestones, chain span gaps, and Sec. 23 Registration Act delay audits."""
    timestamps: List[Dict[str, Any]] = []
    for d in docs:
        exec_raw = _entity_first(d, "Document date")
        reg_raw = _entity_first(d, "Registration date")
        reg_no = _entity_first(d, "Registration number") or _entity_first(d, "Khata number") or "-"
        seller = _entity_first(d, "Seller") or _entity_first(d, "Previous owner") or "-"
        buyer = _entity_first(d, "Buyer") or "-"

        exec_dt = _parse_dt(exec_raw) if exec_raw else None
        reg_dt = _parse_dt(reg_raw) if reg_raw else None
        delay_days: Optional[int] = None
        statutory_status = "Timestamp Verified"
        severity = "OK"

        if exec_dt and reg_dt:
            delay_days = (reg_dt - exec_dt).days
            if delay_days < 0:
                statutory_status = f"Impossible Sequence (Registered {abs(delay_days)} days before Execution)"
                severity = "CRITICAL"
            elif delay_days > 120:
                statutory_status = f"Sec. 23 Late Registration Alert ({delay_days} days > 120-day limit)"
                severity = "HIGH"
            else:
                statutory_status = f"Presented within Sec. 23 4-Month Window ({delay_days} days)"
                severity = "OK"
        elif reg_raw and not exec_raw:
            statutory_status = f"Registered on {reg_raw} (Execution date not separate)"
        elif exec_raw and not reg_raw:
            statutory_status = f"Executed / Issued on {exec_raw}"

        timestamps.append(
            {
                "document": d.filename,
                "category": d.selected_category,
                "execution_date": exec_raw or "-",
                "registration_date": reg_raw or "-",
                "reg_no": reg_no,
                "parties": f"{seller} -> {buyer}" if (seller != "-" or buyer != "-") else "Party pending",
                "delay_days": delay_days,
                "statutory_status": statutory_status,
                "severity": severity,
                "sha256_short": d.integrity.sha256_hex[:14] if d.integrity else "-",
            }
        )

    events = build_chronology(docs)
    milestones: List[Dict[str, Any]] = []
    prev_dt: Optional[datetime] = None
    doc_sha_map = {d.filename: (d.integrity.sha256_hex[:12] if d.integrity else "-") for d in docs}

    for idx, ev in enumerate(events, start=1):
        cur_dt = _parse_dt(ev.event_date)
        gap_lbl = "Initial Record" if idx == 1 else "Chronological Entry"
        if cur_dt and prev_dt:
            delta_days = (cur_dt - prev_dt).days
            if delta_days < 0:
                gap_lbl = f"Out-of-order date ({delta_days}d)"
            elif delta_days >= 365:
                gap_lbl = f"+{round(delta_days / 365.25, 1)} yrs later"
            elif delta_days >= 30:
                gap_lbl = f"+{delta_days // 30} mo later"
            elif delta_days > 0:
                gap_lbl = f"+{delta_days} days later"
            else:
                gap_lbl = "Same date window"
        if cur_dt:
            prev_dt = cur_dt

        milestones.append(
            {
                "step": idx,
                "date": ev.event_date,
                "date_role": ev.date_role,
                "event_type": ev.event_type,
                "parties": ev.parties or "Not specified",
                "document": ev.document_name,
                "page": ev.page_number,
                "gap_label": gap_lbl,
                "summary": ev.summary,
                "sha256_prefix": doc_sha_map.get(ev.document_name, "-"),
            }
        )

    years = sorted({int(m["date"][-4:]) for m in milestones if len(m["date"]) >= 4 and m["date"][-4:].isdigit()})
    if not years:
        years = sorted({_parse_dt(m["date"]).year for m in milestones if _parse_dt(m["date"])})
    span_summary = (
        f"{years[0]} to {years[-1]} ({max(1, years[-1] - years[0])}-year timeline across {len(milestones)} milestone(s))"
        if len(years) >= 2
        else (f"{years[0]} ({len(milestones)} dated milestone(s))" if years else f"{len(milestones)} extracted event(s)")
    )

    return {
        "timestamps": timestamps,
        "milestones": milestones,
        "span_summary": span_summary,
    }


def build_title_chain_svg(docs: List[DocumentAnalysisResult], timeline_data: Optional[Dict[str, Any]] = None) -> str:
    """Render a crisp Coastal Teal & Mint SVG chronological Chain-of-Title & Timestamp diagram."""
    tl = timeline_data or analyze_timeline_and_timestamps(docs)
    nodes = (tl.get("milestones") or [])[:6]
    if not nodes:
        nodes = [
            {
                "date": _entity_first(d, "Registration date") or _entity_first(d, "Document date") or "Undated",
                "event_type": d.selected_category,
                "parties": f"{_entity_first(d, 'Seller') or 'Prior'} -> {_entity_first(d, 'Buyer') or 'Current'}",
                "gap_label": d.filename[:22],
                "document": d.filename,
            }
            for d in docs[:5]
        ]
    if not nodes:
        return ""

    box_w, box_h, gap_x = 188, 96, 36
    pad_x = 18
    total_w = max(560, pad_x * 2 + len(nodes) * box_w + max(0, len(nodes) - 1) * gap_x)
    total_h = 148
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 {total_w} {total_h}" style="max-width:100%;height:auto;">',
        '<defs><marker id="pmTealArrow" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">'
        '<polygon points="0 0, 8 3.5, 0 7" fill="#0F5B57"/></marker></defs>',
        f'<rect width="{total_w}" height="{total_h}" rx="12" fill="#F6FAF9" stroke="#C9E0DC"/>',
        '<text x="18" y="22" font-size="11" font-weight="600" fill="#0F5B57">CHRONOLOGICAL OWNERSHIP &amp; DOCUMENTARY TIMESTAMP FLOW</text>',
    ]
    for i, node in enumerate(nodes):
        x = pad_x + i * (box_w + gap_x)
        y = 34
        dt_txt = _html.escape(str(node.get("date", "-"))[:18])
        ev_txt = _html.escape(str(node.get("event_type", "Record"))[:24])
        pt_txt = _html.escape(str(node.get("parties", "-"))[:27])
        gap_txt = _html.escape(str(node.get("gap_label", "-"))[:24])
        is_warn = "late" in gap_txt.lower() or "out-of-order" in gap_txt.lower()
        stroke_col = "#B91C1C" if is_warn else "#0F5B57"
        hdr_fill = "#FEE2E2" if is_warn else "#E2F1EF"
        parts.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="10" fill="#FFFFFF" stroke="{stroke_col}" stroke-width="1.4"/>')
        parts.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="24" rx="10" fill="{hdr_fill}"/>')
        parts.append(f'<text x="{x + 10}" y="{y + 16}" font-size="10.5" font-weight="600" fill="{stroke_col}">{dt_txt}</text>')
        parts.append(f'<text x="{x + 10}" y="{y + 42}" font-size="10.5" font-weight="600" fill="#16302E">{ev_txt}</text>')
        parts.append(f'<text x="{x + 10}" y="{y + 60}" font-size="9.5" fill="#415B58">{pt_txt}</text>')
        parts.append(f'<text x="{x + 10}" y="{y + 80}" font-size="9" font-weight="600" fill="#0F766E">{gap_txt}</text>')
        if i < len(nodes) - 1:
            ax1 = x + box_w + 3
            ax2 = x + box_w + gap_x - 4
            ay = y + box_h // 2
            parts.append(f'<line x1="{ax1}" y1="{ay}" x2="{ax2}" y2="{ay}" stroke="#0F5B57" stroke-width="1.8" marker-end="url(#pmTealArrow)"/>')
    parts.append("</svg>")
    return "\n".join(parts)

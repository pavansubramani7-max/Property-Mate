"""Plotly analytics charts with readable Times New Roman typography and clear evidence colors."""

from __future__ import annotations

from typing import Dict, List

import plotly.graph_objects as go

from components.theme import FONT_FAMILY, PALETTE, style_plotly_figure
from database.models import PropertyEvidenceRiskIndex, SessionVerificationResult


def build_risk_distribution_chart(risk_index: PropertyEvidenceRiskIndex, *, is_3d: bool = False) -> go.Figure:
    """Visualize the 5 explainable Risk Index dimension scores."""
    cats = list(risk_index.category_scores.keys())
    scores = [float(risk_index.category_scores[c]) for c in cats]
    weights = [int(round(risk_index.category_weights.get(c, 0.0) * 100)) for c in cats]
    colors = [
        PALETTE["red"] if s >= 60 else (PALETTE["amber"] if s >= 35 else PALETTE["green"])
        for s in scores
    ]

    if is_3d:
        fig = go.Figure(
            go.Scatter3d(
                x=list(range(len(cats))),
                y=weights,
                z=scores,
                mode="markers+text",
                text=[f"{c[:18]} ({s:.0f}%)" for c, s in zip(cats, scores)],
                textfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["text"]),
                marker=dict(size=[max(13, s * 0.22 + 10) for s in scores], color=colors, opacity=0.94),
                hovertext=[f"{c}<br>Score: {s:.1f}/100 | Weight: {w}%" for c, s, w in zip(cats, scores, weights)],
                hoverinfo="text",
            )
        )
        style_plotly_figure(fig, title="Risk dimensions · weight and severity", height=460)
        fig.update_layout(
            scene=dict(
                bgcolor="#FFFFFF",
                aspectmode="data",
                xaxis=dict(title=dict(text="Dimension", font=dict(size=14)), tickvals=list(range(len(cats))), ticktext=[c[:18] for c in cats], gridcolor=PALETTE["grid"], tickfont=dict(size=13)),
                yaxis=dict(title=dict(text="Weight (%)", font=dict(size=14)), gridcolor=PALETTE["grid"], tickfont=dict(size=13)),
                zaxis=dict(title=dict(text="Risk score", font=dict(size=14)), gridcolor=PALETTE["grid"], tickfont=dict(size=13)),
                camera=dict(eye=dict(x=1.5, y=1.5, z=1.15), projection=dict(type="orthographic")),
            )
        )
        return fig

    fig = go.Figure(
        go.Bar(
            x=cats,
            y=scores,
            marker_color=colors,
            text=[f"{s:.0f}/100 (w={w}%)" for s, w in zip(scores, weights)],
            textposition="outside",
            textfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["text"]),
        )
    )
    style_plotly_figure(fig, title="Evidence risk by category", height=420)
    fig.update_yaxes(range=[0, 115], gridcolor=PALETTE["grid"], title="Risk Score (0–100)")
    fig.update_xaxes(gridcolor=PALETTE["grid"])
    return fig


def build_document_confidence_chart(session_res: SessionVerificationResult) -> go.Figure:
    """Plot document classification confidence and mean OCR quality per uploaded record."""
    names = [d.filename[:24] for d in session_res.documents]
    cls_conf = [round(float(d.category_confidence or 0.0) * 100.0, 1) for d in session_res.documents]
    ocr_conf: List[float] = []
    for d in session_res.documents:
        confs = [float(p.mean_ocr_confidence or 0.0) for p in d.pages]
        ocr_conf.append(round(sum(confs) / len(confs), 1) if confs else 0.0)

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Category confidence", x=names, y=cls_conf, marker_color=PALETTE["blue"]))
    fig.add_trace(go.Bar(name="Mean OCR quality", x=names, y=ocr_conf, marker_color=PALETTE["green"]))
    fig.update_layout(barmode="group")
    style_plotly_figure(fig, title="Document confidence and OCR quality", height=420)
    fig.update_yaxes(range=[0, 115], gridcolor=PALETTE["grid"], title="Percentage (%)")
    return fig


def build_discrepancy_severity_chart(session_res: SessionVerificationResult) -> go.Figure:
    """Summarize findings and review items across all uploaded workspace documents."""
    counts = {"Critical / High": 0, "Moderate / Review": 0, "Missing Evidence": 0, "Verified Records": 0}
    for d in session_res.documents:
        counts["Verified Records"] += len(d.entities)
        for f in d.findings:
            if f.finding_type == "missing_field":
                counts["Missing Evidence"] += 1
            elif f.finding_type in {"survey_discrepancy", "date_inconsistency"}:
                counts["Critical / High"] += 1
            else:
                counts["Moderate / Review"] += 1

    fig = go.Figure(
        go.Pie(
            labels=list(counts.keys()),
            values=list(counts.values()),
            hole=0.48,
            marker=dict(colors=[PALETTE["red"], PALETTE["amber"], PALETTE["violet"], PALETTE["green"]]),
            textfont=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        )
    )
    style_plotly_figure(fig, title="Evidence and review item mix", height=420)
    return fig


def build_five_dimension_risk_radar(five_risk: List[Dict[str, object]]) -> go.Figure:
    """Module 8: Interactive 5-Category Multidimensional Risk Intelligence radar chart."""
    categories = [str(r["Category"]) for r in five_risk]
    scores = [float(r["Score"]) for r in five_risk]
    if categories:
        categories_closed = categories + [categories[0]]
        scores_closed = scores + [scores[0]]
    else:
        categories_closed, scores_closed = ["No Data"], [0.0]

    fig = go.Figure(
        go.Scatterpolar(
            r=scores_closed,
            theta=categories_closed,
            fill="toself",
            fillcolor="rgba(15, 118, 110, 0.18)",
            line=dict(color=PALETTE["teal"], width=3),
            marker=dict(color=PALETTE["teal"], size=8),
            name="Evidence Risk Score (0-100)",
        )
    )
    style_plotly_figure(fig, title="Property risk dimensions", height=440)
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(248, 250, 252, 0.96)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=PALETTE["grid"], tickfont=dict(family=FONT_FAMILY, size=12, color=PALETTE["muted"])),
            angularaxis=dict(gridcolor=PALETTE["grid"], tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["text"])),
        ),
        showlegend=False,
    )
    return fig


def build_historical_risk_timeline_chart(events: List[Dict[str, object]]) -> go.Figure:
    """Module 4 & 8: Interactive chronological scatter view of reconstructed property events."""
    if not events:
        fig = go.Figure()
        return style_plotly_figure(fig, title="No chronological events extracted from supplied documents", height=320)

    x_labels = [str(e["event_date"]) for e in events]
    y_cats = [str(e["event_category"]) for e in events]
    hovers = [
        f"<b>{e['event_id']} · {e['event_date']}</b><br>"
        f"Role: {e['event_date_type']}<br>"
        f"Source: {e['source_document']} (p.{e['source_page']})<br>"
        f"Status: {e['verification_status']}<br>"
        f"<i>{str(e.get('description', ''))[:130]}</i>"
        for e in events
    ]
    colors = [
        PALETTE["green"] if "verified" in str(e["verification_status"]).lower()
        else (PALETTE["amber"] if "review" in str(e["verification_status"]).lower() or "recital" in str(e["verification_status"]).lower() else PALETTE["blue"])
        for e in events
    ]

    fig = go.Figure(
        go.Scatter(
            x=x_labels,
            y=y_cats,
            mode="markers+lines",
            line=dict(color="rgba(148, 163, 184, 0.45)", width=1.6, dash="dot"),
            marker=dict(size=14, color=colors, line=dict(color="#FFFFFF", width=1.8)),
            hovertemplate="%{customdata}<extra></extra>",
            customdata=hovers,
            name="Historical Events",
        )
    )
    style_plotly_figure(fig, title="Property event chronology", height=430)
    fig.update_xaxes(tickangle=0, tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["muted"]))
    return fig


def build_twelve_dimension_risk_heatmap(risk_items: List[Dict[str, object]]) -> go.Figure:
    """Part 3: 12-Category Risk Severity Heatmap separated cleanly from AI Confidence."""
    sev_levels = ["INFORMATIONAL", "LOW", "MODERATE", "HIGH", "CRITICAL"]
    sev_idx_map = {s: i for i, s in enumerate(sev_levels)}

    cats = [str(r.get("risk_category", "")) for r in risk_items]
    z_vals = []
    for row in risk_items:
        severity_index = sev_idx_map.get(str(row.get("severity", "INFORMATIONAL")), 0)
        z_vals.append([float(severity_index + 1) if severity_index == j else 0.0 for j in range(len(sev_levels))])
    hover_txt = [
        [
            f"<b>{r.get('risk_category')}</b><br>Severity: {sev}<br>AI Confidence: {float(r.get('confidence', 0.8)):.0%}<br><i>{str(r.get('explanation', ''))[:120]}</i>"
            if sev_idx_map.get(str(r.get("severity", "INFORMATIONAL")), 0) == j
            else ""
            for j, sev in enumerate(sev_levels)
        ]
        for r in risk_items
    ]

    fig = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=sev_levels,
            y=cats,
            text=hover_txt,
            hoverinfo="text",
            showscale=False,
            colorscale=[
                [0.0, "#E8EEF4"],
                [0.2, "#0369A1"],
                [0.4, "#18794E"],
                [0.6, "#B45309"],
                [0.8, "#B42318"],
                [1.0, "#7F1D1D"],
            ],
            zmin=0,
            zmax=len(sev_levels),
            xgap=3,
            ygap=3,
        )
    )
    style_plotly_figure(fig, title="Risk severity by category", height=500)
    fig.update_yaxes(autorange="reversed")
    return fig


def build_evidence_coverage_chart(evidence_records: List[Dict[str, object]], completeness_metrics: Dict[str, object]) -> go.Figure:
    """Part 3: Visual comparison of extracted claims, linked evidence, findings & gaps."""
    labels = [
        "Pages Analysed",
        "Entities Identified",
        "Timeline Events",
        "Linked Evidence",
        "Unresolved Conflicts",
        "Unassessed Pillars",
    ]
    values = [
        int(completeness_metrics.get("pages_analysed", 0) or 0),
        int(completeness_metrics.get("entities_identified", 0) or 0),
        int(completeness_metrics.get("events_extracted", 0) or 0),
        len(evidence_records),
        int(completeness_metrics.get("unresolved_inconsistencies", 0) or 0),
        int(completeness_metrics.get("informational_unassessed_risks", 0) or 0),
    ]
    colors = [PALETTE["blue"], PALETTE["green"], PALETTE["violet"], PALETTE["teal"], PALETTE["red"], PALETTE["amber"]]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=colors,
            text=[str(v) for v in values],
            textposition="outside",
        )
    )
    style_plotly_figure(fig, title="Investigation completeness and evidence coverage", height=420)
    return fig

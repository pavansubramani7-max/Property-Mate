"""Enterprise dark-mode theme loader and shared, high-contrast Plotly styling."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

_CSS_PATH = Path(__file__).resolve().parent.parent / "styles" / "main.css"

FONT_FAMILY = "Times New Roman, Times, serif"
BODY_FONT_FAMILY = "Times New Roman, Times, serif"

PALETTE = {
    "bg": "#070B14",
    "paper": "#0F172A",
    "plot": "#0B111E",
    "grid": "rgba(148, 163, 184, 0.14)",
    "text": "#F8FAFC",
    "muted": "#CBD5E1",
    "teal": "#14B8A6",
    "blue": "#38BDF8",
    "gold": "#E2B756",
    "champagne": "#F8FAFC",
    "electric": "#38BDF8",
    "cyan": "#22D3EE",
    "violet": "#A78BFA",
    "green": "#10B981",
    "amber": "#F59E0B",
    "red": "#EF4444",
}


def inject_enterprise_theme() -> None:
    """Inject the shared high-contrast obsidian-gold workspace styling."""
    if _CSS_PATH.exists():
        css = _CSS_PATH.read_text(encoding="utf-8")
        if css:
            st.html(f"<style>{css}</style>")


def style_plotly_figure(fig: Any, *, title: str = "", height: int = 440) -> Any:
    """Apply readable dark typography, crisp contrast, and spacing to Plotly charts."""
    colorway = [
        PALETTE["gold"],
        PALETTE["teal"],
        PALETTE["blue"],
        PALETTE["amber"],
        PALETTE["violet"],
        PALETTE["red"],
        PALETTE["green"],
        "#94A3B8",
    ]
    layout_kwargs = dict(
        template="plotly_dark",
        colorway=colorway,
        font=dict(family=FONT_FAMILY, size=15, color=PALETTE["text"]),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["plot"],
        height=height,
        autosize=True,
        margin=dict(l=42, r=28, t=64 if title else 28, b=42),
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#334155",
            font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        ),
        legend=dict(
            font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
            bgcolor="rgba(15, 23, 42, 0.85)",
            borderwidth=0,
            itemclick="toggle",
            itemdoubleclick="toggleothers",
        ),
    )
    if title:
        layout_kwargs["title"] = dict(
            text=title,
            font=dict(family=FONT_FAMILY, size=18, color=PALETTE["gold"]),
            x=0.02,
            xanchor="left",
            y=0.97,
            yanchor="top",
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        automargin=True,
        tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["muted"]),
        title_font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["grid"],
        linecolor="#334155",
    )
    fig.update_yaxes(
        automargin=True,
        tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["muted"]),
        title_font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["grid"],
        linecolor="#334155",
    )
    return fig

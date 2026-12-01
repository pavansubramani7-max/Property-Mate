"""Enterprise theme loader and shared, readable Plotly styling."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

_CSS_PATH = Path(__file__).resolve().parent.parent / "styles" / "main.css"

FONT_FAMILY = "Inter, Segoe UI, system-ui, -apple-system, sans-serif"
BODY_FONT_FAMILY = "Inter, Segoe UI, system-ui, -apple-system, sans-serif"

PALETTE = {
    "bg": "#F3F5F7",
    "paper": "#FFFFFF",
    "plot": "#FFFFFF",
    "grid": "rgba(47, 74, 99, 0.11)",
    "text": "#131B2B",
    "muted": "#2F4A63",
    "teal": "#5B91A3",
    "blue": "#2F4A63",
    "gold": "#5B91A3",
    "champagne": "#131B2B",
    "electric": "#CFEAE0",
    "cyan": "#5B91A3",
    "violet": "#2F4A63",
    "green": "#237A57",
    "amber": "#B45309",
    "red": "#DC2626",
}


def inject_enterprise_theme() -> None:
    """Inject the shared high-contrast workspace styling."""
    if _CSS_PATH.exists():
        css = _CSS_PATH.read_text(encoding="utf-8")
        if css:
            st.html(f"<style>{css}</style>")


def style_plotly_figure(fig: Any, *, title: str = "", height: int = 460) -> Any:
    """Apply the app's readable typography, contrast, and spacing to a Plotly figure."""
    colorway = [
        PALETTE["teal"],
        PALETTE["blue"],
        PALETTE["amber"],
        PALETTE["violet"],
        PALETTE["red"],
        PALETTE["cyan"],
        PALETTE["green"],
        "#475569",
    ]
    layout_kwargs = dict(
        template="plotly_white",
        colorway=colorway,
        font=dict(family=FONT_FAMILY, size=15, color=PALETTE["text"]),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["plot"],
        height=height,
        autosize=True,
        margin=dict(l=38, r=30, t=68 if title else 30, b=44),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#D7E1EA",
            font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        ),
        legend=dict(
            font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
            bgcolor="rgba(255, 255, 255, 0.88)",
            borderwidth=0,
            itemclick="toggle",
            itemdoubleclick="toggleothers",
        ),
    )
    if title:
        layout_kwargs["title"] = dict(
            text=title,
            font=dict(family=FONT_FAMILY, size=19, color=PALETTE["champagne"]),
            x=0.02,
            xanchor="left",
            y=0.98,
            yanchor="top",
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        automargin=True,
        tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["muted"]),
        title_font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["grid"],
        linecolor="#D7E1EA",
    )
    fig.update_yaxes(
        automargin=True,
        tickfont=dict(family=FONT_FAMILY, size=13, color=PALETTE["muted"]),
        title_font=dict(family=FONT_FAMILY, size=14, color=PALETTE["text"]),
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["grid"],
        linecolor="#D7E1EA",
    )
    return fig

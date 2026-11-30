"""Interactive 3D Property Spatial Model (Parcels, Boundaries, Survey Layers & Building Envelope)."""

from __future__ import annotations

from typing import Dict, List, Sequence

import plotly.graph_objects as go

from components.theme import FONT_FAMILY, PALETTE, style_plotly_figure
from database.models import SessionVerificationResult


def build_3d_property_spatial_figure(
    session_res: SessionVerificationResult,
    *,
    layers: Sequence[str] = ("Land Parcel", "Plot Boundaries", "Building Envelope", "Survey Markers"),
    camera_preset: str = "Top-Down Plan",
) -> go.Figure:
    """Create a traceable interactive 3D spatial diagram grounded in extracted surveys, extents & boundaries."""
    fig = go.Figure()
    surveys = sorted(
        {sy.normalized_number for d in session_res.documents for sy in d.survey_numbers if sy.normalized_number}
    )
    extents = [
        (e.corrected_value or e.original_value)
        for d in session_res.documents
        for e in d.entities
        if e.entity_type == "Property extent"
    ]
    boundaries: Dict[str, str] = {}
    for d in session_res.documents:
        for e in d.entities:
            et_l = e.entity_type.lower()
            if "north" in et_l:
                boundaries["North"] = e.corrected_value or e.original_value
            elif "south" in et_l:
                boundaries["South"] = e.corrected_value or e.original_value
            elif "east" in et_l:
                boundaries["East"] = e.corrected_value or e.original_value
            elif "west" in et_l:
                boundaries["West"] = e.corrected_value or e.original_value

    # Plot coordinates (stylized conceptual parcel scaled cleanly to 100x80 spatial units)
    px0, px1, py0, py1 = 0.0, 100.0, 0.0, 80.0
    if "Land Parcel" in layers:
        fig.add_trace(
            go.Mesh3d(
                x=[px0, px1, px1, px0, px0, px1, px1, px0],
                y=[py0, py0, py1, py1, py0, py0, py1, py1],
                z=[0, 0, 0, 0, 3, 3, 3, 3],
                i=[7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2],
                j=[3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3],
                k=[0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6],
                color="#0F766E",
                opacity=0.22,
                name="Land Parcel (Conceptual Footprint)",
                hovertext=f"Workspace: {session_res.workspace_name}<br>Extent: {extents[0] if extents else 'See uploaded record'}",
                hoverinfo="text",
            )
        )

    if "Building Envelope" in layers:
        # Indicative residential envelope prism on top of land parcel (strictly labelled schematic)
        fig.add_trace(
            go.Mesh3d(
                x=[24, 76, 76, 24, 24, 76, 76, 24],
                y=[20, 20, 60, 60, 20, 20, 60, 60],
                z=[3, 3, 3, 3, 28, 28, 28, 28],
                i=[7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2],
                j=[3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3],
                k=[0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6],
                color="#2563EB",
                opacity=0.30,
                name="Schematic Structure Envelope",
                hovertext="Conceptual spatial envelope (not an architectural measurement or legal survey plan)",
                hoverinfo="text",
            )
        )

    if "Plot Boundaries" in layers:
        bx = [px0, px1, px1, px0, px0]
        by = [py0, py0, py1, py1, py0]
        bz = [3.5, 3.5, 3.5, 3.5, 3.5]
        fig.add_trace(
            go.Scatter3d(
                x=bx,
                y=by,
                z=bz,
                mode="lines",
                line=dict(color="#0F766E", width=4),
                name="Plot Boundary Perimeter",
                hoverinfo="none",
            )
        )
        dir_coords = [
            ("North", 50, 88, 6, boundaries.get("North", "North boundary (see document schedule)")),
            ("South", 50, -8, 6, boundaries.get("South", "South boundary (see document schedule)")),
            ("East", 110, 40, 6, boundaries.get("East", "East boundary (see document schedule)")),
            ("West", -10, 40, 6, boundaries.get("West", "West boundary (see document schedule)")),
        ]
        fig.add_trace(
            go.Scatter3d(
                x=[d[1] for d in dir_coords],
                y=[d[2] for d in dir_coords],
                z=[d[3] for d in dir_coords],
                mode="markers+text",
                text=[d[0] for d in dir_coords],
                textfont=dict(family=FONT_FAMILY, size=14, color="#172B3A"),
                marker=dict(size=9, color="#2563EB", line=dict(color="#FFFFFF", width=1.5)),
                hovertext=[f"<b>{d[0]} Boundary</b><br>{d[4]}" for d in dir_coords],
                hoverinfo="text",
                name="Directional Boundaries",
            )
        )

    if "Survey Markers" in layers and surveys:
        sx = [20 + (idx % 4) * 20 for idx in range(len(surveys[:8]))]
        sy = [40 + (idx // 4) * 16 for idx in range(len(surveys[:8]))]
        sz = [32.0 for _ in surveys[:8]]
        fig.add_trace(
            go.Scatter3d(
                x=sx,
                y=sy,
                z=sz,
                mode="markers+text",
                text=[f"Sy. {s}" for s in surveys[:8]],
                textfont=dict(family=FONT_FAMILY, size=13, color="#18794E"),
                marker=dict(size=10, color="#18794E", symbol="diamond", line=dict(color="#FFFFFF", width=1.5)),
                name="Extracted Survey Nos.",
                hovertext=[f"Survey identifier extracted: {s}" for s in surveys[:8]],
                hoverinfo="text",
            )
        )

    cameras = {
        "Isometric 3D": dict(eye=dict(x=1.55, y=1.55, z=1.15), projection=dict(type="orthographic")),
        "Top-Down Plan": dict(eye=dict(x=0.0, y=0.01, z=2.6), projection=dict(type="orthographic")),
        "Street Front": dict(eye=dict(x=0.0, y=-2.0, z=0.55), projection=dict(type="orthographic")),
    }
    style_plotly_figure(
        fig,
        title=f"Conceptual parcel & boundaries · {session_res.workspace_name}",
        height=560,
    )
    fig.update_layout(
        scene=dict(
            bgcolor="#FFFFFF",
            aspectmode="manual",
            aspectratio=dict(x=1.25, y=1.0, z=0.58),
            xaxis=dict(title="East ↔ West", gridcolor=PALETTE["grid"], showbackground=False, showticklabels=False, showgrid=False, zeroline=False),
            yaxis=dict(title="South ↔ North", gridcolor=PALETTE["grid"], showbackground=False, showticklabels=False, showgrid=False, zeroline=False),
            zaxis=dict(title="Elevation", gridcolor=PALETTE["grid"], showbackground=False, showticklabels=False, showgrid=False, zeroline=False),
            camera=cameras.get(camera_preset, cameras["Isometric 3D"]),
        )
    )
    return fig

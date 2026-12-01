"""Interactive 3D/2D Property Evidence & Risk Knowledge Graph using NetworkX + Plotly Graph Objects."""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

import networkx as nx
import plotly.graph_objects as go

from components.theme import FONT_FAMILY, PALETTE, style_plotly_figure
from database.models import PropertyEvidenceRiskIndex, SessionVerificationResult

NODE_COLORS: Dict[str, str] = {
    "Property": "#9E7316",
    "Ownership": "#18794E",
    "Document": "#0369A1",
    "Mortgage": "#B42318",
    "Litigation": "#B42318",
    "Financial": "#B45309",
    "Survey": "#0F766E",
    "Boundary": "#2563EB",
    "Timeline": "#7C3AED",
    "Evidence": "#475569",
}

RISK_SEVERITY_COLORS: Dict[str, str] = {
    "High": "#B42318",
    "Moderate": "#B45309",
    "Low": "#18794E",
    "Info": "#0369A1",
}


def build_evidence_networkx_graph(
    session_res: SessionVerificationResult,
    risk_index: Optional[PropertyEvidenceRiskIndex] = None,
) -> nx.Graph:
    """Construct a traceable NetworkX property evidence graph strictly from extracted session data."""
    G = nx.Graph()
    prop_id = "central_property"
    ws_label = (session_res.workspace_name or "Subject Property")[:48]
    G.add_node(
        prop_id,
        label=ws_label,
        category="Property",
        severity="Info",
        document="Workspace Root",
        page=1,
        method="workspace_context",
        confidence=1.0,
        detail=f"Central property workspace '{ws_label}' covering {len(session_res.documents)} document(s).",
    )

    for doc in session_res.documents:
        doc_nid = f"doc::{doc.doc_id}"
        G.add_node(
            doc_nid,
            label=f"{doc.filename[:28]} ({doc.selected_category[:18]})",
            category="Document",
            severity="Info",
            document=doc.filename,
            page=1,
            method="document_classifier",
            confidence=float(doc.category_confidence or 0.8),
            detail=f"Category: {doc.detected_category} ({doc.category_confidence:.0%}) · Language: {doc.primary_language} · {doc.page_count} page(s).",
        )
        G.add_edge(prop_id, doc_nid, relation="EVIDENCED_BY")

        # Entities mapped to explicit domains
        for idx, ent in enumerate(doc.entities[:28]):
            et = ent.entity_type
            val = (ent.corrected_value or ent.original_value or "").strip()
            if not val:
                continue
            if et in {"Seller", "Buyer", "Previous owner", "Witness"}:
                cat = "Ownership"
            elif et in {"Sale consideration", "Guidance value", "Stamp duty", "Consideration"}:
                cat = "Financial"
            elif et in {"North boundary", "South boundary", "East boundary", "West boundary"} or "boundary" in et.lower():
                cat = "Boundary"
            elif et in {"Document date", "Registration date"}:
                cat = "Timeline"
            else:
                cat = "Evidence"

            nid = f"ent::{doc.doc_id}::{cat}::{et}::{val.lower()[:28]}"
            if nid not in G:
                G.add_node(
                    nid,
                    label=f"{et}: {val[:26]}",
                    category=cat,
                    severity="Low",
                    document=doc.filename,
                    page=ent.page_number,
                    method=ent.extraction_method or "ner_extractor",
                    confidence=round(float(ent.confidence or 85.0) / 100.0, 2),
                    detail=f"{et} = '{val}' (verbatim extracted from {doc.filename}, p.{ent.page_number}).",
                )
            G.add_edge(doc_nid, nid, relation=et.upper().replace(" ", "_"))
            if cat in {"Ownership", "Financial", "Boundary"}:
                G.add_edge(prop_id, nid, relation=f"HAS_{cat.upper()}")

        # Survey records
        for sy in doc.survey_numbers[:12]:
            snid = f"sy::{sy.normalized_number}"
            if snid not in G:
                G.add_node(
                    snid,
                    label=f"Survey {sy.normalized_number}",
                    category="Survey",
                    severity="Low",
                    document=doc.filename,
                    page=sy.page_number,
                    method="survey_extractor",
                    confidence=round(float(sy.confidence or 90.0) / 100.0, 2),
                    detail=f"Survey '{sy.raw_text}' normalized to '{sy.normalized_number}' ({doc.filename}, p.{sy.page_number}).",
                )
                G.add_edge(prop_id, snid, relation="BEARS_SURVEY")
            G.add_edge(doc_nid, snid, relation="MENTIONS_SURVEY")

        # Mortgage signals
        if doc.mortgage_analysis and doc.mortgage_analysis.is_mortgage_related:
            mnid = f"mort::{doc.doc_id}"
            m_types = ", ".join(doc.mortgage_analysis.mortgage_types_detected[:2]) or "Mortgage Reference"
            G.add_node(
                mnid,
                label=f"Mortgage: {m_types[:28]}",
                category="Mortgage",
                severity="Moderate",
                document=doc.filename,
                page=1,
                method="section_58_engine",
                confidence=0.88,
                detail=f"{m_types} · Release status: {doc.mortgage_analysis.closure_or_release_evidence}.",
            )
            G.add_edge(prop_id, mnid, relation="HAS_ENCUMBRANCE_REF")
            G.add_edge(doc_nid, mnid, relation="DISCLOSES_MORTGAGE")

        # Litigation clauses
        for cl in doc.clauses:
            if "litigation" in cl.clause_type.lower() or "restriction" in cl.clause_type.lower():
                lnid = f"lit::{doc.doc_id}::{cl.clause_id}"
                G.add_node(
                    lnid,
                    label=f"{cl.clause_type[:28]}",
                    category="Litigation",
                    severity="Moderate",
                    document=doc.filename,
                    page=cl.page_number,
                    method="clause_classifier",
                    confidence=round(float(cl.confidence or 0.85) / 100.0 if float(cl.confidence or 0.85) > 1.0 else float(cl.confidence or 0.85), 2),
                    detail=f"Clause '{cl.clause_type}': {(cl.snippet or cl.explanation or '')[:140]}",
                )
                G.add_edge(doc_nid, lnid, relation="CONTAINS_CLAUSE")
                G.add_edge(prop_id, lnid, relation="HAS_RESTRICTION")

        # Discrepancies & review findings -> Evidence risk nodes
        for fnd in doc.findings[:12]:
            sev = "High" if fnd.finding_type in {"survey_discrepancy", "date_inconsistency"} else "Moderate"
            fnid = f"find::{fnd.finding_id}"
            G.add_node(
                fnid,
                label=f"Flag: {fnd.field_name[:26]}",
                category="Evidence",
                severity=sev,
                document=doc.filename,
                page=fnd.page_number,
                method=fnd.finding_type,
                confidence=0.85,
                detail=f"{fnd.explanation} (Extracted: '{fnd.extracted_text}')",
            )
            G.add_edge(doc_nid, fnid, relation="FLAGGED_IN")

    # Risk Index factors + Chronology events
    if risk_index:
        for rf in risk_index.factors[:10]:
            rnid = f"risk::{rf.risk_id}"
            G.add_node(
                rnid,
                label=f"Risk ({rf.severity}): {rf.finding[:26]}",
                category="Evidence",
                severity=rf.severity if rf.severity in RISK_SEVERITY_COLORS else "Moderate",
                document=rf.evidence_reference,
                page=rf.page,
                method=risk_index.model_version,
                confidence=rf.confidence,
                detail=f"[{rf.category}] {rf.finding}. {rf.explanation}",
            )
            G.add_edge(prop_id, rnid, relation="RISK_FACTOR")

    if session_res.knowledge_graph:
        for idx, ev in enumerate(session_res.knowledge_graph.chronology[:8]):
            tnid = f"time::{idx}::{ev.event_date}"
            G.add_node(
                tnid,
                label=f"{ev.event_date}: {ev.event_type[:20]}",
                category="Timeline",
                severity="Info",
                document=ev.document_name,
                page=ev.page_number,
                method="chronology_builder",
                confidence=0.92,
                detail=f"{ev.event_date} ({ev.date_role}) · Parties: {ev.parties} · {ev.summary}",
            )
            G.add_edge(prop_id, tnid, relation="TIMELINE_EVENT")

    return G


def _radial_sector_layout(
    graph: nx.Graph,
    *,
    dim: int,
    center_id: str,
    group_key: str,
) -> Dict[str, List[float]]:
    """Arrange evidence by domain around a fixed property hub for a calmer graph."""
    preferred_order = [
        "Document", "Ownership", "Survey", "Boundary", "Financial",
        "Mortgage", "Litigation", "Timeline", "Evidence",
        "Central Property", "Source Deed", "Prior Owner / Seller",
        "Buyer / Current Owner", "Witness / Officer", "Ownership Event",
        "Charge / MODT / EC Record", "Release / Discharge Verified",
        "Discharge Gap Warning", "Borrower / Mortgagor",
        "Lender / Financial Institution", "Chain Gap Alert",
    ]
    order_index = {value: index for index, value in enumerate(preferred_order)}
    groups: Dict[str, List[str]] = {}
    for node_id, data in graph.nodes(data=True):
        if node_id == center_id:
            continue
        group = str(data.get(group_key, "Other"))
        groups.setdefault(group, []).append(node_id)

    ordered_groups = sorted(
        groups,
        key=lambda value: (order_index.get(value, len(order_index)), value.casefold()),
    )
    positions: Dict[str, List[float]] = {}
    if center_id in graph:
        positions[center_id] = [0.0] * dim

    group_count = max(1, len(ordered_groups))
    sector_width = (2.0 * math.pi) / group_count
    for group_index, group in enumerate(ordered_groups):
        nodes = sorted(
            groups[group],
            key=lambda node_id: str(graph.nodes[node_id].get("label", node_id)).casefold(),
        )
        angle_center = -math.pi / 2.0 + group_index * sector_width
        half_span = sector_width * 0.42
        for node_index, node_id in enumerate(nodes):
            ring_index = node_index // 12
            ring_nodes = nodes[ring_index * 12 : (ring_index + 1) * 12]
            ring_position = node_index % 12
            if len(ring_nodes) == 1:
                angle = angle_center
            else:
                fraction = ring_position / (len(ring_nodes) - 1)
                angle = angle_center - half_span + (2.0 * half_span * fraction)
            radius = 2.1 + ring_index * 0.72
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            if dim == 3:
                z = (group_index - (group_count - 1) / 2.0) * 0.42 + ring_index * 0.18
                positions[node_id] = [x, y, z]
            else:
                positions[node_id] = [x, y]
    return positions


def build_plotly_evidence_figure(
    G: nx.Graph,
    *,
    is_3d: bool = True,
    allowed_categories: Optional[Sequence[str]] = None,
    allowed_severities: Optional[Sequence[str]] = None,
    highlight_node_id: Optional[str] = None,
    show_leaf_labels: bool = False,
) -> Tuple[go.Figure, List[Dict[str, object]]]:
    """Render NetworkX evidence graph as interactive Plotly 3D or 2D figure + inspectable metadata."""
    keep_nodes = [
        nid
        for nid, data in G.nodes(data=True)
        if nid == "central_property"
        or (
            (not allowed_categories or data.get("category") in allowed_categories)
            and (not allowed_severities or data.get("severity") in allowed_severities)
        )
    ]
    subG = G.subgraph(keep_nodes).copy()
    if len(subG) == 0:
        fig = go.Figure()
        return style_plotly_figure(fig, title="No matching evidence nodes for active filters"), []

    dim = 3 if is_3d else 2
    pos = _radial_sector_layout(
        subG,
        dim=dim,
        center_id="central_property",
        group_key="category",
    )

    edge_x: List[Optional[float]] = []
    edge_y: List[Optional[float]] = []
    edge_z: List[Optional[float]] = []
    for u, v in subG.edges():
        pu, pv = pos[u], pos[v]
        edge_x.extend([float(pu[0]), float(pv[0]), None])
        edge_y.extend([float(pu[1]), float(pv[1]), None])
        if is_3d:
            edge_z.extend([float(pu[2]), float(pv[2]), None])

    fig = go.Figure()
    if is_3d:
        fig.add_trace(
            go.Scatter3d(
                x=edge_x,
                y=edge_y,
                z=edge_z,
                mode="lines",
                line=dict(color="rgba(71, 94, 112, 0.34)", width=1.7),
                hoverinfo="none",
                name="Evidence links",
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=edge_x,
                y=edge_y,
                mode="lines",
                line=dict(color="rgba(71, 94, 112, 0.38)", width=1.4),
                hoverinfo="none",
                name="Evidence links",
            )
        )

    # Group nodes by category cleanly — display labels on primary hubs/alerts or when requested
    metadata_rows: List[Dict[str, object]] = []
    categories_present = sorted({str(d.get("category", "Evidence")) for _, d in subG.nodes(data=True)})
    for cat in categories_present:
        cat_nodes = [(nid, d) for nid, d in subG.nodes(data=True) if d.get("category") == cat]
        nx_vals, ny_vals, nz_vals, texts, hovers, sizes, line_colors = [], [], [], [], [], [], []
        for nid, d in cat_nodes:
            p = pos[nid]
            nx_vals.append(float(p[0]))
            ny_vals.append(float(p[1]))
            if is_3d:
                nz_vals.append(float(p[2]))
            is_sel = nid == highlight_node_id
            is_hub = (
                nid == "central_property"
                or is_sel
                or (cat == "Document" and len(cat_nodes) <= 4)
                or (cat in {"Mortgage", "Litigation"} and len(cat_nodes) <= 2)
            )
            raw_lbl = str(d.get("label", nid))
            texts.append(raw_lbl[:22] if (is_hub or show_leaf_labels) else "")
            hovers.append(
                f"<b>{d.get('label')}</b><br>"
                f"Domain: {cat} | Severity: {d.get('severity')}<br>"
                f"Source: {d.get('document')} (Page {d.get('page')})<br>"
                f"Method: {d.get('method')} | Conf: {float(d.get('confidence', 0.8)):.0%}<br>"
                f"<i>{str(d.get('detail', ''))[:140]}</i>"
            )
            base_size = 23 if cat == "Property" else (16 if cat == "Document" else 12)
            sizes.append(base_size + (6 if is_sel else 0))
            line_colors.append("#0F172A" if is_sel else "#FFFFFF")
            metadata_rows.append({"id": nid, **d})

        marker_cfg = dict(
            size=sizes,
            color=NODE_COLORS.get(cat, "#64748B"),
            line=dict(color=line_colors, width=1.5),
            opacity=0.96,
        )
        if is_3d:
            fig.add_trace(
                go.Scatter3d(
                    x=nx_vals,
                    y=ny_vals,
                    z=nz_vals,
                    mode="markers+text",
                    name=cat,
                    text=texts,
                    textposition="top center",
                    textfont=dict(family=FONT_FAMILY, size=12, color=PALETTE["text"]),
                    hovertemplate="%{customdata}<extra></extra>",
                    customdata=hovers,
                    marker=marker_cfg,
                )
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=nx_vals,
                    y=ny_vals,
                    mode="markers+text",
                    name=cat,
                    text=texts,
                    textposition="top center",
                    textfont=dict(family=FONT_FAMILY, size=12, color=PALETTE["text"]),
                    hovertemplate="%{customdata}<extra></extra>",
                    customdata=hovers,
                    marker=marker_cfg,
                )
            )

    style_plotly_figure(
        fig,
        title=f"Evidence graph · {len(subG)} nodes · {subG.number_of_edges()} links",
        height=620,
    )
    if is_3d:
        fig.update_layout(
            scene=dict(
                bgcolor="#FFFFFF",
                aspectmode="data",
                xaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                yaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                zaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                camera=dict(eye=dict(x=1.45, y=1.45, z=1.2), projection=dict(type="orthographic")),
            )
        )
    else:
        fig.update_xaxes(visible=False, showgrid=False, zeroline=False)
        fig.update_yaxes(visible=False, showgrid=False, zeroline=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=-0.16, xanchor="left", x=0.02),
        margin=dict(l=18, r=18, t=72, b=82),
    )
    return fig, metadata_rows


def _render_domain_network_plotly(
    G: nx.Graph,
    *,
    title: str,
    is_3d: bool,
    role_colors: Dict[str, str],
    central_id: str = "central_property",
    height: int = 520,
    show_leaf_labels: bool = False,
) -> Tuple[go.Figure, List[Dict[str, object]]]:
    """Shared renderer for specialized 3D/2D Ownership and Mortgage relationship graphs."""
    if len(G) == 0:
        fig = go.Figure()
        return style_plotly_figure(fig, title=title, height=height), []

    pos = _radial_sector_layout(
        G,
        dim=3 if is_3d else 2,
        center_id=central_id,
        group_key="role",
    )

    edge_x: List[Optional[float]] = []
    edge_y: List[Optional[float]] = []
    edge_z: List[Optional[float]] = []
    for u, v in G.edges():
        pu, pv = pos[u], pos[v]
        edge_x.extend([float(pu[0]), float(pv[0]), None])
        edge_y.extend([float(pu[1]), float(pv[1]), None])
        if is_3d:
            edge_z.extend([float(pu[2]), float(pv[2]), None])

    fig = go.Figure()
    if is_3d:
        fig.add_trace(
            go.Scatter3d(
                x=edge_x, y=edge_y, z=edge_z, mode="lines",
                line=dict(color="rgba(71, 94, 112, 0.34)", width=1.7),
                hoverinfo="none", name="Chain links",
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=edge_x, y=edge_y, mode="lines",
                line=dict(color="rgba(71, 94, 112, 0.38)", width=1.4),
                hoverinfo="none", name="Chain links",
            )
        )

    metadata: List[Dict[str, object]] = []
    roles = sorted({str(d.get("role", "Other")) for _, d in G.nodes(data=True)})
    for role in roles:
        rnodes = [(nid, d) for nid, d in G.nodes(data=True) if d.get("role") == role]
        xs, ys, zs, texts, hovers, sizes = [], [], [], [], [], []
        for nid, d in rnodes:
            p = pos[nid]
            xs.append(float(p[0]))
            ys.append(float(p[1]))
            if is_3d:
                zs.append(float(p[2]))
            is_key_node = (
                nid == central_id
                or any(k in role for k in ("Gap", "Absent"))
                or (len(rnodes) <= 2 and any(k in role for k in ("Seller", "Buyer", "Borrower", "Lender")))
            )
            texts.append(str(d.get("label", nid))[:22] if (is_key_node or show_leaf_labels) else "")
            hovers.append(
                f"<b>{d.get('label')}</b><br>Role: {role}<br>"
                f"Source: {d.get('source', 'Supplied records')}<br>"
                f"<i>{d.get('detail', '')}</i>"
            )
            sizes.append(23 if nid == central_id else (15 if "Gap" in role or "Absent" in role else 12))
            metadata.append({"id": nid, **d})

        marker_cfg = dict(
            size=sizes,
            color=role_colors.get(role, "#60A5FA"),
            line=dict(color="#FFFFFF" if "Gap" in role else "#FFFFFF", width=1.5),
            opacity=0.96,
        )
        trace_cls = go.Scatter3d if is_3d else go.Scatter
        trace_kwargs = dict(
            x=xs, y=ys, mode="markers+text", name=role, text=texts,
            textposition="top center", textfont=dict(family=FONT_FAMILY, size=12, color=PALETTE["text"]),
            hovertemplate="%{customdata}<extra></extra>", customdata=hovers, marker=marker_cfg,
        )
        if is_3d:
            trace_kwargs["z"] = zs
        fig.add_trace(trace_cls(**trace_kwargs))

    style_plotly_figure(fig, title=title, height=height)
    if is_3d:
        fig.update_layout(
            scene=dict(
                bgcolor="#FFFFFF",
                aspectmode="data",
                xaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                yaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                zaxis=dict(showbackground=False, showticklabels=False, showgrid=False, zeroline=False, title=""),
                camera=dict(eye=dict(x=1.45, y=1.35, z=1.2), projection=dict(type="orthographic")),
            )
        )
    else:
        fig.update_xaxes(visible=False, showgrid=False, zeroline=False)
        fig.update_yaxes(visible=False, showgrid=False, zeroline=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=-0.16, xanchor="left", x=0.02),
        margin=dict(l=18, r=18, t=72, b=82),
    )
    return fig, metadata


def build_3d_ownership_graph_figure(
    session_res: SessionVerificationResult,
    report: Dict[str, Any],
    *,
    is_3d: bool = True,
    role_filter: Optional[Sequence[str]] = None,
) -> Tuple[go.Figure, List[Dict[str, object]]]:
    """Module 5: Dedicated 3D Ownership Relationship Graph connecting Property, Sellers, Buyers & Deeds."""
    role_colors = {
        "Central Property": "#0F766E",
        "Prior Owner / Seller": "#B45309",
        "Buyer / Current Owner": "#18794E",
        "Witness / Officer": "#2563EB",
        "Ownership Event": "#475569",
        "Source Deed": "#0E7490",
        "Chain Gap Alert": "#B42318",
    }
    G = nx.Graph()
    ex = report.get("executive_summary", {})
    prop_label = ex.get("property_identity", session_res.workspace_name or "Property Parcel")
    G.add_node(
        "central_property",
        label=f"Property: {str(prop_label)[:30]}",
        role="Central Property",
        source=f"{len(session_res.documents)} supplied record(s)",
        detail="Subject property parcel reconstructed from uploaded deeds & municipal records.",
    )

    def _split_names(raw_val: str) -> List[str]:
        if not raw_val or "Not available" in raw_val:
            return []
        return [p.strip() for p in raw_val.split(",") if p.strip()][:6]

    sellers = _split_names(str(ex.get("sellers_previous", "")))
    buyers = _split_names(str(ex.get("owners_buyers", "")))
    for i, s in enumerate(sellers):
        sid = f"seller::{i}"
        G.add_node(sid, label=f"Seller: {s[:26]}", role="Prior Owner / Seller", source="Conveyance / Deed recitals", detail=f"Transferor / Prior Owner: {s}")
        G.add_edge(sid, "central_property")
    for i, b in enumerate(buyers):
        bid = f"buyer::{i}"
        G.add_node(bid, label=f"Buyer: {b[:26]}", role="Buyer / Current Owner", source="Deed / Khata extract", detail=f"Acquirer / Recorded Holder: {b}")
        G.add_edge("central_property", bid)

    for doc in session_res.documents:
        dnid = f"doc::{doc.doc_id}"
        G.add_node(dnid, label=f"{doc.filename[:24]}", role="Source Deed", source=f"{doc.filename} ({doc.selected_category})", detail=f"{doc.selected_category} · {doc.page_count} page(s)")
        G.add_edge("central_property", dnid)
        for ent in [e for e in doc.entities if e.entity_type in {"Witness / Officer"}][:3]:
            wnid = f"wit::{doc.doc_id}::{ent.original_value[:14]}"
            G.add_node(wnid, label=f"Officer/Witness: {ent.original_value[:22]}", role="Witness / Officer", source=f"{doc.filename}:p.{ent.page_number}", detail=ent.original_value)
            G.add_edge(dnid, wnid)

    for ev in [e for e in report.get("events", []) if any(k in e["event_category"].lower() for k in ("sale", "ownership", "partition", "gift", "khata", "link", "registration"))][:8]:
        evid = f"ev::{ev['event_id']}"
        G.add_node(evid, label=f"{ev['event_date']}: {ev['event_category'][:20]}", role="Ownership Event", source=f"{ev['source_document']} p.{ev['source_page']}", detail=ev["description"])
        G.add_edge("central_property", evid)

    # Flag missing chain links honestly without concluding invalid title
    missing_recs = report.get("missing_records", [])
    if not sellers or any("mother" in m.lower() or "previous" in m.lower() or "sale" in m.lower() for m in missing_recs):
        G.add_node(
            "gap::prior_chain",
            label="Unverified Prior Link / Seller Gap",
            role="Chain Gap Alert",
            source="Evidence completeness check",
            detail="Earlier link/mother deeds or complete transferor chain were not supplied; verify certified prior deeds.",
        )
        G.add_edge("central_property", "gap::prior_chain")

    if role_filter:
        keep = [n for n, d in G.nodes(data=True) if n == "central_property" or d.get("role") in role_filter]
        G = G.subgraph(keep).copy()

    return _render_domain_network_plotly(
        G,
        title=f"{'3D' if is_3d else '2D'} Ownership & Chain-of-Title Relationship Graph ({len(G)} nodes)",
        is_3d=is_3d,
        role_colors=role_colors,
    )


def build_3d_mortgage_graph_figure(
    session_res: SessionVerificationResult,
    report: Dict[str, Any],
    *,
    is_3d: bool = True,
) -> Tuple[go.Figure, List[Dict[str, object]]]:
    """Module 6: Dedicated 3D Mortgage, Charge & Release Lifecycle Graph."""
    role_colors = {
        "Central Property": "#0F766E",
        "Borrower / Mortgagor": "#B45309",
        "Lender / Financial Institution": "#2563EB",
        "Charge / MODT / EC Record": "#475569",
        "Release / Discharge Verified": "#18794E",
        "Discharge Gap Warning": "#B42318",
    }
    G = nx.Graph()
    ex = report.get("executive_summary", {})
    G.add_node(
        "central_property",
        label=f"Property: {str(ex.get('property_identity', session_res.workspace_name))[:28]}",
        role="Central Property",
        source=f"{len(session_res.documents)} supplied record(s)",
        detail="Subject collateral / property inspected for charge creation & discharge records.",
    )

    m_rows = report.get("mortgage_rows", [])
    if not m_rows:
        G.add_node(
            "no_mortgage_supplied",
            label="No Mortgage / MODT Supplied",
            role="Release / Discharge Verified",
            source="Uploaded document bundle",
            detail="No explicit mortgage, MODT, or charge instrument was supplied. Confirm via certified 15–30 yr EC.",
        )
        G.add_edge("central_property", "no_mortgage_supplied")
    else:
        for idx, mr in enumerate(m_rows):
            doc_name = str(mr.get("Document", f"Doc-{idx+1}"))
            mid = f"mort::{idx}"
            G.add_node(
                mid,
                label=f"{doc_name[:20]} ({mr.get('Mortgage Types', 'Charge')[:18]})",
                role="Charge / MODT / EC Record",
                source=doc_name,
                detail=str(mr.get("Status Note", "")),
            )
            G.add_edge("central_property", mid)

            borrower = str(mr.get("Borrower (Mortgagor)", ""))
            if borrower and "Not available" not in borrower:
                bid = f"borr::{idx}"
                G.add_node(bid, label=f"Borrower: {borrower[:22]}", role="Borrower / Mortgagor", source=doc_name, detail=borrower)
                G.add_edge(mid, bid)

            lender = str(mr.get("Lender (Mortgagee)", ""))
            if lender and "Not available" not in lender:
                lid = f"lend::{idx}"
                G.add_node(lid, label=f"Lender: {lender[:24]}", role="Lender / Financial Institution", source=doc_name, detail=lender)
                G.add_edge(mid, lid)

            rel = str(mr.get("Release / Closure Evidence", ""))
            has_release = "present" in rel.lower()
            rid = f"rel::{idx}"
            G.add_node(
                rid,
                label="Discharge / Release Present" if has_release else "Release / NOC Evidence Absent",
                role="Release / Discharge Verified" if has_release else "Discharge Gap Warning",
                source=doc_name,
                detail=str(mr.get("Status Note", "")),
            )
            G.add_edge(mid, rid)

    return _render_domain_network_plotly(
        G,
        title=f"{'3D' if is_3d else '2D'} Mortgage & Encumbrance Lifecycle Graph ({len(G)} nodes)",
        is_3d=is_3d,
        role_colors=role_colors,
    )

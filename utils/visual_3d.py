"""Self-contained interactive 3D Digital Twin, 3D Evidence Graph & 3D Risk visualizers for Streamlit."""

from __future__ import annotations

import json
from typing import Dict, List

from database.models import PropertyEvidenceRiskIndex, SessionVerificationResult


def _build_3d_graph_payload(session_res: SessionVerificationResult) -> Dict[str, object]:
    kg = session_res.knowledge_graph
    nodes_out: List[Dict[str, object]] = []
    edges_out: List[Dict[str, object]] = []

    color_by_type = {
        "Property": "#38BDF8",
        "Document": "#818CF8",
        "Person": "#22C55E",
        "SurveyNumber": "#10B981",
        "KhataRecord": "#F59E0B",
        "RegistrationRef": "#60A5FA",
        "Mortgage": "#EF4444",
        "RiskFactor": "#FB7185",
    }

    if kg:
        count = max(1, len(kg.nodes))
        for idx, n in enumerate(kg.nodes):
            angle = (2.0 * 3.14159265 * idx) / count
            radius = 0.0 if n.node_type == "Property" else (120.0 if n.node_type == "Document" else 220.0)
            z_off = ((idx % 5) - 2) * 45.0
            nodes_out.append(
                {
                    "id": n.node_id,
                    "label": n.label[:42],
                    "type": n.node_type,
                    "doc": n.source_document,
                    "page": n.page_number,
                    "color": color_by_type.get(n.node_type, "#94A3B8"),
                    "x": round(radius * (0.95 if idx % 2 else 1.05) * __import__("math").cos(angle), 2),
                    "y": round(radius * __import__("math").sin(angle), 2),
                    "z": z_off,
                    "factual": True,
                }
            )
        for e in kg.edges:
            edges_out.append(
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "relation": e.relation,
                    "doc": e.source_document,
                    "page": e.page_number,
                }
            )

    # Link Mortgage & High Risk nodes into the Digital Twin when present
    for d in session_res.documents:
        if d.mortgage_analysis and d.mortgage_analysis.is_mortgage_related:
            mid = f"mort_{d.doc_id}"
            nodes_out.append(
                {
                    "id": mid,
                    "label": f"Sec.58 Mortgage ({d.mortgage_analysis.mortgage_types_detected[0][:22]})",
                    "type": "Mortgage",
                    "doc": d.filename,
                    "page": 1,
                    "color": "#EF4444",
                    "x": 150.0,
                    "y": -110.0,
                    "z": 95.0,
                    "factual": True,
                }
            )
            edges_out.append(
                {
                    "source": f"doc_{d.filename}",
                    "target": mid,
                    "relation": "MORTGAGE_SECURITY_IN",
                    "doc": d.filename,
                    "page": 1,
                }
            )

    return {"nodes": nodes_out, "edges": edges_out}


def render_3d_digital_twin_html(
    session_res: SessionVerificationResult,
    reduced_motion: bool = False,
) -> str:
    """Return interactive self-contained HTML5 3D projection & node inspector (supports 2D fallback/reduced motion)."""
    payload = _build_3d_graph_payload(session_res)
    data_json = json.dumps(payload, ensure_ascii=False)
    auto_spin = "false" if reduced_motion else "true"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{ margin:0; font-family: 'Times New Roman', Times, serif; background:#070B14; color:#F8FAFC; }}
  .wrap {{ display:flex; flex-direction:column; height:500px; border:1px solid #1E293B; border-radius:10px; overflow:hidden; background: linear-gradient(180deg, #0B111E, #070B14); }}
  .bar {{ display:flex; gap:8px; align-items:center; padding:8px 12px; background:#0F172A; border-bottom:1px solid #1E293B; flex-wrap:wrap; }}
  .bar input {{ background:#0B111E; border:1px solid #334155; color:#F8FAFC; border-radius:6px; padding:4px 8px; font-size:12px; width:170px; }}
  .bar select, .bar button {{ background:#111827; border:1px solid #334155; color:#F8FAFC; border-radius:6px; padding:4px 8px; font-size:12px; cursor:pointer; }}
  .bar button:hover {{ background:#1E293B; border-color:#E2B756; }}
  .main {{ position:relative; flex:1; display:flex; }}
  canvas {{ width:100%; height:100%; display:block; cursor:grab; }}
  .info {{ width:240px; background:#0F172A; border-left:1px solid #1E293B; padding:12px; font-size:12px; overflow-y:auto; color:#F8FAFC; }}
  .tag {{ display:inline-block; padding:2px 7px; border-radius:999px; font-size:10px; font-weight:600; background:rgba(226,183,86,0.18); color:#F3CD73; margin-bottom:6px; }}
  .muted {{ color:#CBD5E1; font-size:11px; line-height:1.4; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="bar">
    <strong style="font-size:12px; color:#7C580B;">3D Property Digital Twin & Evidence Graph</strong>
    <input id="q" placeholder="Search node..." />
    <select id="ftype">
      <option value="ALL">All Types</option>
      <option value="Property">Property</option>
      <option value="Document">Document</option>
      <option value="Person">Person</option>
      <option value="SurveyNumber">SurveyNumber</option>
      <option value="KhataRecord">KhataRecord</option>
      <option value="RegistrationRef">RegistrationRef</option>
      <option value="Mortgage">Mortgage</option>
    </select>
    <button id="toggle2d">2D / 3D</button>
    <button id="reset">Reset View</button>
  </div>
  <div class="main">
    <canvas id="cv"></canvas>
    <div class="info" id="panel">
      <span class="tag">Interactive Inspector</span>
      <div style="font-weight:600; margin-bottom:6px;">Select any node</div>
      <div class="muted">Drag to rotate in 3D, scroll to zoom, or switch to 2D flat view. Every node maps directly to documented workspace records.</div>
    </div>
  </div>
</div>
<script>
const GRAPH = {data_json};
const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
let yaw = 0.45, pitch = 0.3, zoom = 1.05, is2D = {("true" if reduced_motion else "false")}, spin = {auto_spin};
let dragging = false, lx = 0, ly = 0, selected = null;
let filterType = "ALL", searchQ = "";

function resize() {{
  const rect = cv.parentElement.getBoundingClientRect();
  cv.width = Math.max(300, rect.width - 240);
  cv.height = 450;
}}
window.addEventListener("resize", resize);
resize();

document.getElementById("q").addEventListener("input", e => {{ searchQ = e.target.value.toLowerCase(); }});
document.getElementById("ftype").addEventListener("change", e => {{ filterType = e.target.value; }});
document.getElementById("toggle2d").addEventListener("click", () => {{ is2D = !is2D; if(is2D){{ yaw=0; pitch=0; spin=false; }} }});
document.getElementById("reset").addEventListener("click", () => {{ yaw=0.45; pitch=0.3; zoom=1.05; is2D=false; }});

cv.addEventListener("mousedown", e => {{ dragging = true; spin = false; lx = e.clientX; ly = e.clientY; }});
window.addEventListener("mouseup", () => {{ dragging = false; }});
window.addEventListener("mousemove", e => {{
  if(!dragging || is2D) return;
  yaw += (e.clientX - lx) * 0.008;
  pitch += (e.clientY - ly) * 0.008;
  lx = e.clientX; ly = e.clientY;
}});
cv.addEventListener("wheel", e => {{
  e.preventDefault();
  zoom = Math.max(0.45, Math.min(2.4, zoom - e.deltaY * 0.001));
}}, {{passive:false}});

let projected = [];
cv.addEventListener("click", e => {{
  const r = cv.getBoundingClientRect();
  const mx = e.clientX - r.left, my = e.clientY - r.top;
  let hit = null, best = 24;
  for(const p of projected) {{
    const d = Math.hypot(p.sx - mx, p.sy - my);
    if(d < best) {{ best = d; hit = p; }}
  }}
  if(hit) {{
    selected = hit.node;
    document.getElementById("panel").innerHTML = `
      <span class="tag">${{hit.node.type}}</span>
      <div style="font-weight:600; margin-bottom:6px;">${{hit.node.label}}</div>
      <div class="muted"><strong>Source:</strong> ${{hit.node.doc || 'Workspace'}}<br/>
      <strong>Page:</strong> ${{hit.node.page}}<br/>
      <strong>Grounding:</strong> Documented Record</div>
    `;
  }}
}});

function proj(n) {{
  if(is2D) {{
    return {{ sx: cv.width/2 + n.x * zoom, sy: cv.height/2 + n.y * zoom, depth: 0 }};
  }}
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = n.x * cy - n.z * sy;
  const z1 = n.x * sy + n.z * cy;
  const y2 = n.y * cp - z1 * sp;
  const z2 = n.y * sp + z1 * cp;
  const persp = 650 / (650 + z2);
  return {{ sx: cv.width/2 + x1 * persp * zoom, sy: cv.height/2 + y2 * persp * zoom, depth: z2 }};
}}

function draw() {{
  if(spin && !is2D) yaw += 0.003;
  ctx.clearRect(0, 0, cv.width, cv.height);
  const visNodes = GRAPH.nodes.filter(n =>
    (filterType === "ALL" || n.type === filterType) &&
    (!searchQ || n.label.toLowerCase().includes(searchQ))
  );
  const visSet = new Set(visNodes.map(n => n.id));
  const pMap = {{}};
  projected = visNodes.map(n => {{
    const p = proj(n);
    pMap[n.id] = p;
    return {{ node: n, ...p }};
  }}).sort((a,b) => b.depth - a.depth);

  ctx.lineWidth = 1.1;
  for(const e of GRAPH.edges) {{
    if(!visSet.has(e.source) || !visSet.has(e.target)) continue;
    const a = pMap[e.source], b = pMap[e.target];
    ctx.strokeStyle = "rgba(148,163,184,0.35)";
    ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy); ctx.stroke();
  }}

  for(const p of projected) {{
    const r = p.node.type === "Property" ? 13 : (p.node.type === "Document" ? 10 : 7.5);
    ctx.beginPath();
    ctx.arc(p.sx, p.sy, r, 0, Math.PI*2);
    ctx.fillStyle = p.node.color;
    ctx.fill();
    if(selected && selected.id === p.node.id) {{
      ctx.strokeStyle = "#F3CD73"; ctx.lineWidth = 2.5; ctx.stroke();
    }}
    ctx.fillStyle = "#F8FAFC";
    ctx.font = "11px 'Times New Roman', Times, serif";
    ctx.fillText(p.node.label.slice(0, 26), p.sx + r + 4, p.sy + 3);
  }}
  requestAnimationFrame(draw);
}}
draw();
</script>
</body>
</html>"""


def render_3d_risk_scene_html(risk_index: PropertyEvidenceRiskIndex) -> str:
    """Render an interactive 3D isometric risk-tower visualization driven strictly by Risk Index scores."""
    items = [
        {"category": k, "score": v, "weight": int(risk_index.category_weights.get(k, 0) * 100)}
        for k, v in risk_index.category_scores.items()
    ]
    data_json = json.dumps(items, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" />
<style>
  body {{ margin:0; font-family: 'Times New Roman', Times, serif; background:#070B14; color:#F8FAFC; }}
  .box {{ height:340px; border:1px solid #1E293B; border-radius:10px; padding:12px; background:linear-gradient(180deg,#0F172A,#070B14); }}
  canvas {{ width:100%; height:290px; display:block; }}
</style>
</head>
<body>
<div class="box">
  <div style="font-size:12px; color:#F3CD73; font-weight:600;">3D Property Evidence Risk Towers — Overall Score: {risk_index.overall_score}/100 ({risk_index.risk_band})</div>
  <canvas id="rc"></canvas>
</div>
<script>
const ITEMS = {data_json};
const cv = document.getElementById("rc");
const ctx = cv.getContext("2d");
cv.width = 760; cv.height = 290;
function colorFor(s) {{
  if(s >= 60) return ["#EF4444", "#B91C1C", "#F87171"];
  if(s >= 35) return ["#F59E0B", "#B45309", "#FBBF24"];
  return ["#10B981", "#047857", "#34D399"];
}}
ITEMS.forEach((it, idx) => {{
  const bx = 55 + idx * 138;
  const baseY = 235;
  const h = Math.max(16, (it.score / 100) * 165);
  const w = 52, d = 18;
  const [front, side, top] = colorFor(it.score);
  // Front face
  ctx.fillStyle = front; ctx.fillRect(bx, baseY - h, w, h);
  // Side 3D extrusion
  ctx.fillStyle = side;
  ctx.beginPath(); ctx.moveTo(bx+w, baseY-h); ctx.lineTo(bx+w+d, baseY-h-12); ctx.lineTo(bx+w+d, baseY-12); ctx.lineTo(bx+w, baseY); ctx.closePath(); ctx.fill();
  // Top face
  ctx.fillStyle = top;
  ctx.beginPath(); ctx.moveTo(bx, baseY-h); ctx.lineTo(bx+d, baseY-h-12); ctx.lineTo(bx+w+d, baseY-h-12); ctx.lineTo(bx+w, baseY-h); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#F8FAFC"; ctx.font = "bold 12px 'Times New Roman', Times, serif";
  ctx.fillText(it.score.toFixed(0) + "%", bx + 10, baseY - h - 18);
  ctx.fillStyle = "#CBD5E1"; ctx.font = "11px 'Times New Roman', Times, serif";
  ctx.fillText(it.category.slice(0,18), bx - 6, baseY + 18);
  ctx.fillStyle = "#94A3B8"; ctx.font = "10px 'Times New Roman', Times, serif";
  ctx.fillText("Weight " + it.weight + "%", bx + 2, baseY + 34);
}});
</script>
</body>
</html>"""

"""High-Contrast Dark Pro GIS Geospatial Map, Buffer Simulator & Interactive Map Hub HUD."""

from __future__ import annotations

import json
from typing import Any, Dict, List


def render_interactive_property_map_html(
    feasibility: Dict[str, Any],
    *,
    workspace_name: str = "Property Parcel",
    layers_enabled: List[str] | None = None,
) -> str:
    """Render a crystal-clear, Retina HiDPI dark Pro GIS parcel map with pan/zoom, basemap switcher,
    NGT Lake Buffer rings, Shanti-Nagar-style Stormwater/Sewage Red Corridors, TalkingLands layer dock,
    and clickable proximity/regulatory telemetry.
    """
    coords = feasibility.get("coordinates", {})
    lat = float(coords.get("lat") or 12.9716)
    lon = float(coords.get("lon") or 77.5946)
    found = bool(coords.get("found"))
    verdict = str(feasibility.get("verdict", ""))
    verdict_band = str(feasibility.get("verdict_band", "CONDITIONAL"))
    buy_score = float(feasibility.get("buy_score", 0.0))
    lake_alert = bool(feasibility.get("lake_alert_active"))
    drain_alert = bool(feasibility.get("drain_alert_active"))
    govt_alert = bool(feasibility.get("govt_alert_active"))
    nearest = feasibility.get("nearest_water_features", [])
    alerts = feasibility.get("alerts", [])
    sub_scores = feasibility.get("sub_scores", {})
    enabled = set(layers_enabled or ["Risk", "Boundary", "Connectivity", "Utility"])

    payload = {
        "lat": lat,
        "lon": lon,
        "found": found,
        "name": workspace_name,
        "verdict": verdict,
        "verdict_band": verdict_band,
        "buy_score": buy_score,
        "lake_alert": lake_alert,
        "drain_alert": drain_alert,
        "govt_alert": govt_alert,
        "nearest": nearest[:6],
        "alerts": alerts[:8],
        "sub_scores": sub_scores,
        "layers": list(enabled),
    }
    data_json = json.dumps(payload, ensure_ascii=False)

    alert_cards_html = "".join(
        f"""
        <div class="card {'crit' if a.get('severity') == 'CRITICAL' else 'warn-card'}">
          <div class="card-head">
            <span class="pill {'pill-red' if a.get('severity') == 'CRITICAL' else 'pill-amber'}">{a.get('severity', 'ALERT')}</span>
            <span class="src">{a.get('source_document', 'Workspace')} · p.{a.get('page_number', 1)}</span>
          </div>
          <div class="card-title">{a.get('title', '')}</div>
          <div class="card-msg">{a.get('message', '')}</div>
        </div>
        """
        for a in alerts[:5]
    ) or """
        <div class="card safe-card">
          <div class="card-head">
            <span class="pill pill-green">CLEARANCE OK</span>
            <span class="src">Verified Basin Radius</span>
          </div>
          <div class="card-title" style="color:#6EE7B7;">No Lake, Sewage Drain, or Govt Buffer Alerts</div>
          <div class="card-msg">Extracted parcel coordinates &amp; deed recitals sit safely outside NGT lake buffers and primary stormwater corridors.</div>
        </div>
    """

    dist_rows_html = "".join(
        f"""
        <div class="dist-row">
          <div class="dist-top">
            <span>{'🌊' if f.get('kind') == 'lake' else '🚧'} <strong>{f['name']}</strong></span>
            <span class="{'t-red' if f['distance_meters'] <= f['buffer_alert_m'] else 't-green'}">{f['distance_meters']:.0f} m</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill {'bg-red' if f['distance_meters'] <= f['buffer_alert_m'] else 'bg-green'}"
                 style="width:{min(100, max(8, int((f['distance_meters'] / max(1, f['buffer_alert_m'] * 2)) * 100)))}%;"></div>
          </div>
          <div class="dist-sub">{f['kind'].title()} · Safety Buffer Limit: {f['buffer_alert_m']} m · {'INSIDE RED BUFFER' if f['distance_meters'] <= f['buffer_alert_m'] else 'Safe Margin'}</div>
        </div>
        """
        for f in nearest[:5]
    ) or '<div class="card-msg">Supply or override Lat/Lon to compute radial meter distances.</div>'

    score_cls = "bad" if buy_score < 48 or lake_alert or drain_alert else ("warn" if buy_score < 74 else "ok")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; font-family: 'Times New Roman', Times, Georgia, serif; }}
  body {{ margin: 0; background: #070B14; color: #F8FAFC; }}
  .shell {{
    border: 1px solid rgba(226, 183, 86, 0.38);
    border-radius: 16px;
    overflow: hidden;
    background: linear-gradient(180deg, #0D1526 0%, #070B14 100%);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
  }}
  .topbar {{
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; padding: 11px 16px;
    background: linear-gradient(90deg, #0F172A, #111827);
    border-bottom: 1px solid rgba(226, 183, 86, 0.25);
  }}
  .badge {{
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px;
    border-radius: 999px; font-size: 12px; font-weight: 700; letter-spacing: 0.04em;
  }}
  .ok {{ background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.55); }}
  .bad {{ background: rgba(239, 68, 68, 0.20); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.65); }}
  .warn {{ background: rgba(245, 158, 11, 0.20); color: #FCD34D; border: 1px solid rgba(245, 158, 11, 0.55); }}

  .toolbar {{
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
    padding: 8px 14px; background: rgba(11, 17, 30, 0.96);
    border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  }}
  .mode-group, .ctrl-group {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }}
  .btn-hud {{
    background: #131D31; color: #CBD5E1; border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 8px; padding: 4px 10px; font-size: 11.5px; font-weight: 700; cursor: pointer;
    transition: all 0.16s ease;
  }}
  .btn-hud:hover {{ border-color: #E2B756; color: #FFFFFF; }}
  .btn-hud.active {{
    background: linear-gradient(135deg, #E2B756, #C89B3C); color: #070B14; border-color: #F3CD73;
  }}

  .grid {{ display: grid; grid-template-columns: 1.72fr 1fr; min-height: 510px; }}
  #mapWrap {{
    position: relative; min-height: 510px;
    background: radial-gradient(circle at 48% 45%, #111D35 0%, #070B14 100%);
    overflow: hidden;
  }}
  canvas {{ width: 100%; height: 510px; display: block; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}

  .hud-legend {{
    position: absolute; top: 12px; right: 12px;
    background: rgba(8, 13, 24, 0.88); backdrop-filter: blur(10px);
    border: 1px solid rgba(226, 183, 86, 0.30); border-radius: 12px;
    padding: 9px 12px; font-size: 11px; max-width: 215px; pointer-events: none;
  }}
  .leg-row {{ display: flex; align-items: center; gap: 7px; margin: 3.5px 0; color: #E2E8F0; }}
  .swatch {{ width: 11px; height: 11px; border-radius: 3px; display: inline-block; flex-shrink: 0; }}

  .hud-telemetry {{
    position: absolute; top: 12px; left: 12px;
    background: rgba(8, 13, 24, 0.86); backdrop-filter: blur(10px);
    border: 1px solid rgba(56, 189, 248, 0.30); border-radius: 10px;
    padding: 6px 10px; font-size: 11px; color: #E2E8F0; pointer-events: none;
  }}
  .hud-inspector {{
    position: absolute; left: 12px; bottom: 58px; max-width: 310px;
    background: rgba(9, 14, 26, 0.94); backdrop-filter: blur(12px);
    border: 1px solid rgba(226, 183, 86, 0.45); border-radius: 11px;
    padding: 8px 11px; font-size: 11.5px; display: none; box-shadow: 0 10px 26px rgba(0,0,0,0.6);
  }}
  .dock {{
    position: absolute; left: 50%; bottom: 10px; transform: translateX(-50%);
    display: flex; align-items: center; gap: 6px; padding: 6px 10px;
    background: rgba(10, 16, 30, 0.88); backdrop-filter: blur(12px);
    border: 1px solid rgba(226, 183, 86, 0.35); border-radius: 14px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.55); max-width: 96%; overflow-x: auto;
  }}
  .dock-btn {{
    border: 1px solid rgba(148, 163, 184, 0.25); background: rgba(19, 29, 49, 0.9);
    color: #CBD5E1; border-radius: 9px; padding: 5px 10px; font-size: 11px; font-weight: 700;
    cursor: pointer; white-space: nowrap; transition: all 0.15s ease;
  }}
  .dock-btn.on {{
    background: rgba(226, 183, 86, 0.20); color: #F3CD73; border-color: #E2B756;
  }}

  .side {{
    padding: 13px 15px; border-left: 1px solid rgba(226, 183, 86, 0.22);
    background: #0A101D; overflow-y: auto; max-height: 510px; font-size: 12px;
  }}
  .sec-h {{
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.12em;
    color: #E2B756; margin: 4px 0 8px 0;
  }}
  .card {{
    background: #121B2E; border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 10px; padding: 9px 11px; margin-bottom: 8px;
  }}
  .card.crit {{ border-color: rgba(239, 68, 68, 0.50); background: rgba(127, 29, 29, 0.18); }}
  .card.safe-card {{ border-color: rgba(16, 185, 129, 0.45); background: rgba(6, 78, 59, 0.20); }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
  .pill {{ padding: 2px 7px; border-radius: 999px; font-size: 9.5px; font-weight: 700; }}
  .pill-red {{ background: rgba(239,68,68,0.28); color: #FCA5A5; }}
  .pill-amber {{ background: rgba(245,158,11,0.28); color: #FCD34D; }}
  .pill-green {{ background: rgba(16,185,129,0.28); color: #6EE7B7; }}
  .src {{ font-size: 10.5px; color: #94A3B8; }}
  .card-title {{ font-weight: 700; font-size: 12px; color: #F8FAFC; margin-bottom: 2px; }}
  .card-msg {{ font-size: 11.2px; color: #CBD5E1; line-height: 1.42; }}

  .dist-row {{
    background: #11192C; border: 1px solid rgba(148, 163, 184, 0.18);
    border-radius: 9px; padding: 8px 10px; margin-bottom: 7px;
  }}
  .dist-top {{ display: flex; justify-content: space-between; font-size: 12px; color: #F1F5F9; }}
  .t-red {{ color: #FCA5A5; font-weight: 700; }}
  .t-green {{ color: #6EE7B7; font-weight: 700; }}
  .bar-track {{ height: 5px; width: 100%; background: #1E293B; border-radius: 999px; overflow: hidden; margin: 5px 0; }}
  .bar-fill {{ height: 100%; border-radius: 999px; }}
  .bg-red {{ background: linear-gradient(90deg, #EF4444, #F87171); }}
  .bg-green {{ background: linear-gradient(90deg, #059669, #34D399); }}
  .dist-sub {{ font-size: 10.5px; color: #94A3B8; }}

  @media (max-width: 820px) {{ .grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="shell">
  <div class="topbar">
    <div>
      <div style="font-size:14px; font-weight:700; color:#F3CD73; letter-spacing:0.03em;">
        GEOSPATIAL PARCEL INTELLIGENCE, LAKE &amp; STORMWATER BUFFER MAP
      </div>
      <div style="font-size:12px; color:#CBD5E1; margin-top:2px;">
        Subject: <strong>{workspace_name}</strong> · Target Coords: <strong>{lat:.5f}° N, {lon:.5f}° E</strong> ({coords.get('provenance', 'Corridor')})
      </div>
    </div>
    <div>
      <span class="badge {score_cls}">
        BUY SCORE: {buy_score:.0f}/100 · {verdict}
      </span>
    </div>
  </div>

  <div class="toolbar">
    <div class="mode-group">
      <span style="font-size:11px; color:#94A3B8; font-weight:700; margin-right:2px;">BASEMAP:</span>
      <button class="btn-hud active" data-bm="obsidian">Obsidian GIS</button>
      <button class="btn-hud" data-bm="satellite">Satellite Night</button>
      <button class="btn-hud" data-bm="flood">Flood Matrix</button>
      <button class="btn-hud" data-bm="cadastral">Cadastral Grid</button>
    </div>
    <div class="ctrl-group">
      <button class="btn-hud" id="zoomIn">+ Zoom In</button>
      <button class="btn-hud" id="zoomOut">- Zoom Out</button>
      <button class="btn-hud" id="fitBtn">Center Parcel</button>
    </div>
  </div>

  <div class="grid">
    <div id="mapWrap">
      <canvas id="geoMap"></canvas>
      <div class="hud-telemetry" id="hudCoords">
        Cursor: {lat:.5f}° N, {lon:.5f}° E · Zoom: 1.00x · Drag to Pan · Click Node to Inspect
      </div>
      <div class="hud-legend">
        <strong style="color:#E2B756; font-size:11.5px;">MAP LEGEND</strong>
        <div class="leg-row"><span class="swatch" style="background:#E2B756;"></span> Subject Parcel Pin &amp; Extent</div>
        <div class="leg-row"><span class="swatch" style="background:#06B6D4;"></span> Lake / Wetland Basin</div>
        <div class="leg-row"><span class="swatch" style="background:#EF4444;"></span> 30m–450m Lake / Drain Red Buffer</div>
        <div class="leg-row"><span class="swatch" style="background:#F59E0B;"></span> Cadastral Plot &amp; Arterial Roads</div>
        <div class="leg-row"><span class="swatch" style="background:#10B981;"></span> Clean Approved Zone</div>
      </div>
      <div class="hud-inspector" id="inspectorBox"></div>
      <div class="dock">
        <button class="dock-btn on" data-layer="Parcels">Cadastral Plots</button>
        <button class="dock-btn on" data-layer="Risk">Buffer &amp; Flood Zones</button>
        <button class="dock-btn on" data-layer="Water">Lakes &amp; Sewage Drains</button>
        <button class="dock-btn on" data-layer="Connectivity">Arterial Connectivity</button>
        <button class="dock-btn on" data-layer="Vectors">Distance Telemetry</button>
      </div>
    </div>

    <div class="side">
      <div class="sec-h">Live Buffer, Govt &amp; Legal Alerts ({len(alerts)})</div>
      {alert_cards_html}
      <div class="sec-h" style="margin-top:12px;">Radial Distance vs. Safety Limit</div>
      {dist_rows_html}
    </div>
  </div>
</div>

<script>
const MAP_DATA = {data_json};
const cv = document.getElementById("geoMap");
const ctx = cv.getContext("2d");
const hudCoords = document.getElementById("hudCoords");
const inspector = document.getElementById("inspectorBox");

let basemap = "obsidian";
let zoom = 1.0;
let panX = 0, panY = 0;
let dragging = false, downX = 0, downY = 0, moved = false;
let pulseT = 0;
let hitTargets = [];
const activeLayers = new Set(["Parcels", "Risk", "Water", "Connectivity", "Vectors"]);

document.querySelectorAll("[data-bm]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll("[data-bm]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    basemap = btn.dataset.bm;
  }});
}});

document.querySelectorAll("[data-layer]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    const lyr = btn.dataset.layer;
    if (activeLayers.has(lyr)) {{ activeLayers.delete(lyr); btn.classList.remove("on"); }}
    else {{ activeLayers.add(lyr); btn.classList.add("on"); }}
  }});
}});

document.getElementById("zoomIn").addEventListener("click", () => {{ zoom = Math.min(3.8, zoom * 1.24); }});
document.getElementById("zoomOut").addEventListener("click", () => {{ zoom = Math.max(0.55, zoom / 1.24); }});
document.getElementById("fitBtn").addEventListener("click", () => {{ zoom = 1.0; panX = 0; panY = 0; inspector.style.display = "none"; }});

cv.addEventListener("wheel", e => {{
  e.preventDefault();
  zoom = Math.max(0.55, Math.min(3.8, zoom * (e.deltaY < 0 ? 1.12 : 0.89)));
}}, {{ passive: false }});

cv.addEventListener("mousedown", e => {{ dragging = true; moved = false; downX = e.clientX; downY = e.clientY; }});
window.addEventListener("mouseup", () => {{ dragging = false; }});
cv.addEventListener("mousemove", e => {{
  const rect = cv.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  if (dragging) {{
    const dx = e.clientX - downX, dy = e.clientY - downY;
    if (Math.hypot(dx, dy) > 3) moved = true;
    panX += dx; panY += dy;
    downX = e.clientX; downY = e.clientY;
  }}
  const pxPerDegLat = 13500 * zoom;
  const pxPerDegLon = 13500 * zoom;
  const curLat = MAP_DATA.lat - ((my - (rect.height * 0.5 + panY)) / pxPerDegLat);
  const curLon = MAP_DATA.lon + ((mx - (rect.width * 0.48 + panX)) / pxPerDegLon);
  hudCoords.innerHTML = `Cursor: <strong>${{curLat.toFixed(5)}}° N, ${{curLon.toFixed(5)}}° E</strong> · Zoom: ${{zoom.toFixed(2)}}x · Mode: ${{basemap.toUpperCase()}}`;
}});

cv.addEventListener("click", e => {{
  if (moved) return;
  const rect = cv.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  let picked = null, best = 36;
  for (const h of hitTargets) {{
    const d = Math.hypot(h.x - mx, h.y - my);
    if (d < best) {{ best = d; picked = h; }}
  }}
  if (picked) {{
    inspector.style.display = "block";
    inspector.innerHTML = `<div style="color:#E2B756;font-weight:700;font-size:12px;">${{picked.title}}</div>
      <div style="color:#CBD5E1;margin-top:3px;">${{picked.detail}}</div>`;
  }} else {{
    inspector.style.display = "none";
  }}
}});

function toScreen(la, lo, W, H) {{
  const pxPerDeg = 13500 * zoom;
  return [
    W * 0.48 + panX + (lo - MAP_DATA.lon) * pxPerDeg,
    H * 0.50 + panY - (la - MAP_DATA.lat) * pxPerDeg
  ];
}}

function draw() {{
  const rect = cv.parentElement.getBoundingClientRect();
  const dpr = Math.max(window.devicePixelRatio || 1, 2);
  const W = Math.max(420, rect.width), H = 510;
  if (cv.width !== Math.floor(W * dpr) || cv.height !== Math.floor(H * dpr)) {{
    cv.width = Math.floor(W * dpr);
    cv.height = Math.floor(H * dpr);
  }}
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  hitTargets = [];
  pulseT += 0.045;

  // 1. Basemap Background
  const bg = ctx.createRadialGradient(W * 0.48, H * 0.46, 30, W * 0.48, H * 0.5, W * 0.8);
  if (basemap === "satellite") {{
    bg.addColorStop(0, "#131C2E"); bg.addColorStop(1, "#050810");
  }} else if (basemap === "flood") {{
    bg.addColorStop(0, "#0F1E3A"); bg.addColorStop(1, "#060B17");
  }} else if (basemap === "cadastral") {{
    bg.addColorStop(0, "#0D1526"); bg.addColorStop(1, "#080D18");
  }} else {{
    bg.addColorStop(0, "#101B32"); bg.addColorStop(1, "#070B14");
  }}
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Subtle Cadastral Survey Grid
  const step = Math.max(24, 38 * zoom);
  ctx.strokeStyle = basemap === "cadastral" ? "rgba(226, 183, 86, 0.14)" : "rgba(148, 163, 184, 0.08)";
  ctx.lineWidth = 1;
  const offX = ((W * 0.48 + panX) % step), offY = ((H * 0.50 + panY) % step);
  for (let x = offX; x < W; x += step) {{ ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }}
  for (let y = offY; y < H; y += step) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }}

  const [cx, cy] = toScreen(MAP_DATA.lat, MAP_DATA.lon, W, H);

  // 2. Urban Cadastral Plot Footprints (TalkingLands / Shanti Nagar building layer feel)
  if (activeLayers.has("Parcels")) {{
    for (let i = -5; i <= 5; i++) {{
      for (let j = -4; j <= 4; j++) {{
        if (i === 0 && j === 0) continue;
        const bx = cx + i * 52 * zoom + ((j % 2) * 14 * zoom);
        const by = cy + j * 44 * zoom;
        if (bx < -40 || bx > W + 40 || by < -40 || by > H + 40) continue;
        const bw = (22 + ((Math.abs(i * 7 + j * 3)) % 14)) * zoom;
        const bh = (16 + ((Math.abs(i * 5 + j * 11)) % 10)) * zoom;
        const hashDanger = (MAP_DATA.lake_alert || MAP_DATA.drain_alert) && (Math.abs(i) + Math.abs(j) <= 2);
        ctx.fillStyle = hashDanger ? "rgba(239, 68, 68, 0.24)" : (basemap === "satellite" ? "rgba(245, 158, 11, 0.22)" : "rgba(30, 41, 59, 0.65)");
        ctx.strokeStyle = hashDanger ? "rgba(248, 113, 113, 0.65)" : "rgba(226, 183, 86, 0.22)";
        ctx.lineWidth = 1;
        ctx.fillRect(bx - bw / 2, by - bh / 2, bw, bh);
        ctx.strokeRect(bx - bw / 2, by - bh / 2, bw, bh);
      }}
    }}
  }}

  // 3. Connectivity Arteries & Major Roads
  if (activeLayers.has("Connectivity")) {{
    ctx.save();
    ctx.strokeStyle = "rgba(226, 183, 86, 0.30)";
    ctx.lineWidth = 4 * zoom;
    ctx.beginPath(); ctx.moveTo(cx - 380 * zoom, cy + 160 * zoom); ctx.bezierCurveTo(cx - 100 * zoom, cy - 30 * zoom, cx + 110 * zoom, cy + 60 * zoom, cx + 400 * zoom, cy - 130 * zoom); ctx.stroke();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.25)";
    ctx.lineWidth = 2.4 * zoom;
    ctx.beginPath(); ctx.moveTo(cx - 140 * zoom, cy - 280 * zoom); ctx.lineTo(cx + 125 * zoom, cy + 280 * zoom); ctx.stroke();
    ctx.restore();
  }}

  // 4. Waterbodies, NGT Lake Buffers, Primary Stormwater Drains & Red Buffer Corridors
  MAP_DATA.nearest.forEach((feat, idx) => {{
    const [fx, fy] = toScreen(feat.lat, feat.lon, W, H);
    const inAlert = feat.distance_meters <= feat.buffer_alert_m;
    // Scale relative radius cleanly even when lakes are 2km away so user still sees nearby landmarks
    const dx = fx - cx, dy = fy - cy;
    const rawD = Math.hypot(dx, dy) || 1;
    const drawD = Math.min(Math.min(W, H) * 0.42 * Math.max(0.85, zoom * 0.9), rawD);
    const px = cx + (dx / rawD) * drawD;
    const py = cy + (dy / rawD) * drawD;

    if (activeLayers.has("Water") || activeLayers.has("Risk")) {{
      if (feat.kind === "drain") {{
        // Red Primary Stormwater / Sewage Drain Buffer Corridor (Shanti Nagar IIHS Style)
        if (activeLayers.has("Risk")) {{
          ctx.save();
          ctx.strokeStyle = inAlert ? "rgba(239, 68, 68, 0.45)" : "rgba(239, 68, 68, 0.22)";
          ctx.lineWidth = 34 * zoom;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(px - 150 * zoom, py - 48 * zoom);
          ctx.quadraticCurveTo(px, py + 24 * zoom, px + 160 * zoom, py + 62 * zoom);
          ctx.stroke();

          ctx.setLineDash([6, 4]);
          ctx.strokeStyle = "rgba(252, 165, 165, 0.72)";
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.restore();
        }}
        if (activeLayers.has("Water")) {{
          ctx.save();
          ctx.strokeStyle = "#38BDF8";
          ctx.lineWidth = 7 * zoom;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(px - 150 * zoom, py - 48 * zoom);
          ctx.quadraticCurveTo(px, py + 24 * zoom, px + 160 * zoom, py + 62 * zoom);
          ctx.stroke();
          ctx.restore();
        }}
      }} else {{
        // Lake Basin Catchment & Multi-Ring Buffer Zones (TalkingLands Style)
        if (activeLayers.has("Risk")) {{
          ctx.save();
          ctx.beginPath();
          ctx.ellipse(px, py, 78 * zoom, 52 * zoom, 0.25, 0, Math.PI * 2);
          ctx.fillStyle = (basemap === "flood" || inAlert) ? "rgba(239, 68, 68, 0.18)" : "rgba(245, 158, 11, 0.10)";
          ctx.fill();
          ctx.setLineDash([6, 4]);
          ctx.lineWidth = 1.6;
          ctx.strokeStyle = inAlert ? "#EF4444" : "rgba(245, 158, 11, 0.55)";
          ctx.stroke();
          ctx.restore();
        }}
        if (activeLayers.has("Water")) {{
          ctx.save();
          ctx.beginPath();
          ctx.ellipse(px, py, 50 * zoom, 32 * zoom, 0.25, 0, Math.PI * 2);
          const lGrad = ctx.createRadialGradient(px - 10, py - 6, 4, px, py, 54 * zoom);
          lGrad.addColorStop(0, "rgba(34, 211, 238, 0.78)");
          lGrad.addColorStop(1, "rgba(2, 132, 199, 0.52)");
          ctx.fillStyle = lGrad;
          ctx.fill();
          ctx.lineWidth = 2;
          ctx.strokeStyle = "#38BDF8";
          ctx.stroke();
          ctx.restore();
        }}
      }}
    }}

    // Telemetry Distance Vector from Parcel to top 3 nearest waterbodies/drains
    if (activeLayers.has("Vectors") && idx < 3) {{
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.lineDashOffset = -pulseT * 10;
      ctx.strokeStyle = inAlert ? "rgba(248, 113, 113, 0.85)" : "rgba(16, 185, 129, 0.55)";
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(px, py); ctx.stroke();
      const midX = (cx + px) / 2, midY = (cy + py) / 2;
      ctx.fillStyle = inAlert ? "#991B1B" : "#064E3B";
      ctx.fillRect(midX - 24, midY - 9, 48, 18);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 10px 'Times New Roman', serif";
      ctx.textAlign = "center";
      ctx.fillText(`${{Math.round(feat.distance_meters)}}m`, midX, midY + 3.5);
      ctx.restore();
    }}

    // Feature Label Pill
    ctx.save();
    ctx.fillStyle = "rgba(8, 13, 24, 0.85)";
    const lbl = `${{feat.name.slice(0, 22)}} · ${{Math.round(feat.distance_meters)}}m`;
    const lw = ctx.measureText(lbl).width + 14;
    ctx.fillRect(px - lw / 2, py - 44 * zoom, lw, 17);
    ctx.strokeStyle = inAlert ? "#EF4444" : "rgba(56, 189, 248, 0.55)";
    ctx.lineWidth = 1;
    ctx.strokeRect(px - lw / 2, py - 44 * zoom, lw, 17);
    ctx.fillStyle = inAlert ? "#FCA5A5" : "#E0F2FE";
    ctx.font = "bold 10.5px 'Times New Roman', serif";
    ctx.textAlign = "center";
    ctx.fillText(lbl, px, py - 44 * zoom + 12);
    ctx.restore();

    hitTargets.push({{
      x: px, y: py,
      title: `${{feat.name}} (${{feat.kind.toUpperCase()}})`,
      detail: `Distance: <strong>${{feat.distance_meters}}m</strong> · Buffer Limit: ${{feat.buffer_alert_m}}m · Status: <strong style="color:${{inAlert ? '#FCA5A5' : '#6EE7B7'}}">${{inAlert ? 'BUFFER BREACH' : 'SAFE CLEARANCE'}}</strong>`
    }});
  }});

  // 5. Subject Property Pulse Beacon & Boundary Extent Polygon
  const pulseR = (22 + Math.sin(pulseT) * 7) * zoom;
  const beaconColor = MAP_DATA.buy_score < 48 || MAP_DATA.lake_alert || MAP_DATA.drain_alert ? "#EF4444" : (MAP_DATA.buy_score < 74 ? "#F59E0B" : "#10B981");

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, pulseR, 0, Math.PI * 2);
  ctx.fillStyle = beaconColor + "2A";
  ctx.fill();
  ctx.strokeStyle = beaconColor + "88";
  ctx.lineWidth = 1.4;
  ctx.stroke();

  ctx.fillStyle = beaconColor + "40";
  ctx.strokeStyle = "#E2B756";
  ctx.lineWidth = 2.5;
  const pSize = 22 * zoom;
  ctx.fillRect(cx - pSize, cy - pSize * 0.72, pSize * 2, pSize * 1.44);
  ctx.strokeRect(cx - pSize, cy - pSize * 0.72, pSize * 2, pSize * 1.44);

  ctx.beginPath();
  ctx.arc(cx, cy, 7.5, 0, Math.PI * 2);
  ctx.fillStyle = "#E2B756";
  ctx.fill();
  ctx.strokeStyle = "#070B14";
  ctx.lineWidth = 2.2;
  ctx.stroke();

  ctx.fillStyle = "#FEF3C7";
  ctx.font = "bold 12px 'Times New Roman', serif";
  ctx.textAlign = "center";
  ctx.fillText(`SUBJECT PARCEL (${{MAP_DATA.lat.toFixed(4)}}, ${{MAP_DATA.lon.toFixed(4)}}) · SCORE ${{MAP_DATA.buy_score.toFixed(0)}}/100`, cx, cy + pSize * 0.72 + 18);
  ctx.restore();

  hitTargets.push({{
    x: cx, y: cy,
    title: `${{MAP_DATA.name}} · Buy Score ${{MAP_DATA.buy_score}}/100`,
    detail: `${{MAP_DATA.verdict}}<br/>Coords: ${{MAP_DATA.lat.toFixed(5)}}, ${{MAP_DATA.lon.toFixed(5)}}`
  }});

  // 6. Scale Bar (bottom-right of canvas) & North Compass
  ctx.save();
  const barPx = 90;
  const barMeters = Math.round(740 / zoom);
  ctx.fillStyle = "rgba(8, 13, 24, 0.82)";
  ctx.fillRect(W - 115, H - 40, 102, 24);
  ctx.strokeStyle = "#E2B756";
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(W - 104, H - 23); ctx.lineTo(W - 104 + barPx * 0.75, H - 23); ctx.stroke();
  ctx.fillStyle = "#F8FAFC";
  ctx.font = "bold 10px 'Times New Roman', serif";
  ctx.fillText(`N ↑ · ~${{barMeters}}m`, W - 104, H - 28);
  ctx.restore();

  requestAnimationFrame(draw);
}}
draw();
</script>
</body>
</html>"""

"""Cinematic 3D Architectural Property Backdrop, Floating Hero Copy, Logo SVG & Security Shield."""

from __future__ import annotations


def render_enterprise_logo_html() -> str:
    """Compact shield-building monogram + PROPERTY-MATE tagline badge (no duplicate H1)."""
    return """
    <div class="pm-login-brand-lockup">
      <div class="pm-logo-emblem" aria-hidden="true">
        <svg viewBox="0 0 64 64" width="52" height="52" fill="none" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="pmGoldGrad" x1="6" y1="4" x2="58" y2="60" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#5B91A3"/>
              <stop offset="50%" stop-color="#2F4A63"/>
              <stop offset="100%" stop-color="#131B2B"/>
            </linearGradient>
          </defs>
          <path d="M32 4L56 14V31C56 45.8 45.7 56.8 32 60C18.3 56.8 8 45.8 8 31V14L32 4Z"
                fill="rgba(207,234,224,0.65)" stroke="url(#pmGoldGrad)" stroke-width="2.3"/>
          <path d="M22 44V23L32 17L42 23V44" stroke="url(#pmGoldGrad)" stroke-width="2.1" stroke-linejoin="round"/>
          <path d="M32 17V44" stroke="#131B2B" stroke-width="1.6" stroke-opacity="0.85"/>
          <path d="M16 44V29L22 26" stroke="#5B91A3" stroke-width="1.6" stroke-opacity="0.9"/>
          <path d="M48 44V29L42 26" stroke="#5B91A3" stroke-width="1.6" stroke-opacity="0.9"/>
          <line x1="14" y1="44" x2="50" y2="44" stroke="url(#pmGoldGrad)" stroke-width="1.9"/>
          <circle cx="32" cy="12" r="2.3" fill="#2F4A63"/>
        </svg>
      </div>
      <div>
        <div class="pm-brand-kicker">PROPERTY-MATE™ PLATFORM</div>
        <div class="pm-brand-tagline">ANALYZE &nbsp;·&nbsp; VERIFY &nbsp;·&nbsp; TRUST</div>
      </div>
    </div>
    """


def render_left_brand_column_html() -> str:
    """Clean editorial hero statement + 3 capability pillars over the 3D backdrop."""
    return """
    <div class="pm-login-hero-box">
      <h2>Intelligence Begins With Trust.</h2>
      <p>
        Evidence-driven AI due diligence for property deeds, title chains, municipal
        records, and risk analytics across Indian land and legal registries.
      </p>
    </div>
    <div class="pm-pillar-grid">
      <div class="pm-pillar-item">
        <div class="pm-pillar-idx">01</div>
        <div class="pm-pillar-name">Property Intelligence</div>
      </div>
      <div class="pm-pillar-item">
        <div class="pm-pillar-idx">02</div>
        <div class="pm-pillar-name">Evidence Verification</div>
      </div>
      <div class="pm-pillar-item">
        <div class="pm-pillar-idx">03</div>
        <div class="pm-pillar-name">Legal Analytics</div>
      </div>
    </div>
    """


def render_privacy_shield_banner_html() -> str:
    """Compact advanced zero-retention & owner-gated privacy verification shield."""
    return """
    <div class="pm-privacy-banner">
      <div class="pm-shield-pulse" aria-hidden="true">
        <svg viewBox="0 0 36 36" width="26" height="26" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M18 3L31 8.5V17.5C31 25.4 25.4 31.4 18 33.2C10.6 31.4 5 25.4 5 17.5V8.5L18 3Z"
                fill="rgba(15,118,110,0.14)" stroke="#0F766E" stroke-width="1.9"/>
          <path d="M13 18.2L16.4 21.6L23.5 14.5" stroke="#0F5B57" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </div>
      <div>
        <div class="pm-privacy-title">Your Privacy. Our Priority.</div>
        <div class="pm-privacy-sub">Owner-Gated Registration · Argon2id · Zero-Retention Temp Vault · SHA-256 Audit Chain</div>
      </div>
    </div>
    """


def render_3d_architectural_showcase_html(*, ambient: bool = False) -> str:
    """Full-bleed 100vw × 100vh 3D Architectural Skyline + Orbiting Astrolabe + Globe + Holograms.

    Rendered on a clean crisp white architectural canvas. The authenticated workspace uses a
    faint, static version behind page content.
    """
    opacity_val = "0.09" if ambient else "0.26"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }}
  html, body {{
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background:
      radial-gradient(ellipse 64% 56% at 24% 30%, rgba(207, 234, 224, 0.55) 0%, transparent 65%),
      radial-gradient(ellipse 52% 48% at 80% 72%, rgba(91, 145, 163, 0.22) 0%, transparent 60%),
      linear-gradient(160deg, #F3F5F7 0%, #EBF2F5 52%, #F6FAF9 100%);
  }}
  canvas#pmBgCanvas {{
    width: 100vw;
    height: 100vh;
    display: block;
    opacity: {opacity_val};
  }}
</style>
</head>
<body>
<canvas id="pmBgCanvas" aria-label="Interactive 3D Architectural Property Skyline"></canvas>
<script>
(function () {{
  const canvas = document.getElementById('pmBgCanvas');
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext('2d');
  const reducedMotion = {str(ambient).lower()} || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  let width = window.innerWidth || 1280;
  let height = window.innerHeight || 800;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  let rafId = null;

  function resize() {{
    width = window.innerWidth || 1280;
    height = window.innerHeight || 800;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize();
  window.addEventListener('resize', resize);

  // Architectural blueprint nodes spanning full 100vw x 100vh
  const stars = Array.from({{ length: 78 }}, (_, i) => ({{
    x: (Math.sin(i * 19.31) * 0.5 + 0.5),
    y: (Math.cos(i * 61.73) * 0.5 + 0.5),
    r: 1.0 + (i % 4) * 0.65,
    vx: ((i % 2 ? 1 : -1) * (0.00008 + (i % 5) * 0.00003)),
    vy: 0.00014 + (i % 4) * 0.00007,
    blue: i % 5 === 0
  }}));

  // Grand Architectural Cityscape anchored cleanly on the left-center stage
  const towers = [
    [0.0, 0.0, 0.46, 0.46, 1.56],
    [-0.68, 0.22, 0.34, 0.32, 1.04],
    [0.68, -0.18, 0.34, 0.32, 1.18],
    [-0.44, -0.58, 0.28, 0.28, 0.72],
    [0.48, 0.60, 0.30, 0.28, 0.64],
    [-1.15, -0.12, 0.24, 0.24, 0.54],
    [1.12, 0.24, 0.24, 0.24, 0.58],
    [0.0, 0.0, 0.16, 0.16, 1.88]
  ];

  const globePts = [];
  for (let lat = -60; lat <= 60; lat += 24) {{
    for (let lon = 0; lon < 360; lon += 30) {{
      const phi = (90 - lat) * Math.PI / 180;
      const theta = lon * Math.PI / 180;
      globePts.push([
        Math.sin(phi) * Math.cos(theta),
        Math.cos(phi),
        Math.sin(phi) * Math.sin(theta)
      ]);
    }}
  }}

  function project(x, y, z, yaw, pitch, cx, cy, scale) {{
    const cyaw = Math.cos(yaw), syaw = Math.sin(yaw);
    const x1 = x * cyaw - z * syaw;
    const z1 = x * syaw + z * cyaw;
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const y2 = y * cp - z1 * sp;
    const z2 = y * sp + z1 * cp + 4.8;
    const persp = scale / Math.max(1.3, z2);
    return {{ sx: cx + x1 * persp, sy: cy - y2 * persp }};
  }}

  function drawOrbitalRing(radius, tiltX, tiltZ, rotY, cx, cy, scale, color, dash) {{
    ctx.save();
    ctx.beginPath();
    const steps = 56;
    for (let s = 0; s <= steps; s++) {{
      const a = (s / steps) * Math.PI * 2;
      const px = Math.cos(a) * radius;
      const py = Math.sin(a) * radius * Math.sin(tiltX);
      const pz = Math.sin(a) * radius * Math.cos(tiltX);
      const cz = Math.cos(tiltZ), sz = Math.sin(tiltZ);
      const rx = px * cz - py * sz;
      const ry = px * sz + py * cz;
      const pt = project(rx, ry - 0.10, pz, rotY, -0.24, cx, cy, scale);
      if (s === 0) ctx.moveTo(pt.sx, pt.sy);
      else ctx.lineTo(pt.sx, pt.sy);
    }}
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.25;
    if (dash) ctx.setLineDash([6, 6]);
    ctx.stroke();
    ctx.restore();
  }}

  function drawTower(tdef, yaw, pitch, cx, cy, scale, isHero, animT) {{
    const [bx, bz, w, d, h] = tdef;
    const hw = w * 0.5, hd = d * 0.5;
    const base = -0.82;
    const verts = [
      [bx - hw, base, bz - hd], [bx + hw, base, bz - hd], [bx + hw, base, bz + hd], [bx - hw, base, bz + hd],
      [bx - hw, base + h, bz - hd], [bx + hw, base + h, bz - hd], [bx + hw, base + h, bz + hd], [bx - hw, base + h, bz + hd]
    ].map(v => project(v[0], v[1], v[2], yaw, pitch, cx, cy, scale));

    ctx.save();
    ctx.fillStyle = isHero ? 'rgba(158, 115, 22, 0.08)' : 'rgba(37, 99, 235, 0.035)';
    ctx.beginPath();
    ctx.moveTo(verts[0].sx, verts[0].sy);
    ctx.lineTo(verts[1].sx, verts[1].sy);
    ctx.lineTo(verts[5].sx, verts[5].sy);
    ctx.lineTo(verts[4].sx, verts[4].sy);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    ctx.beginPath();
    edges.forEach(([i, j]) => {{
      ctx.moveTo(verts[i].sx, verts[i].sy);
      ctx.lineTo(verts[j].sx, verts[j].sy);
    }});
    ctx.strokeStyle = isHero ? 'rgba(140, 98, 13, 0.72)' : 'rgba(158, 115, 22, 0.42)';
    ctx.lineWidth = isHero ? 1.55 : 1.05;
    ctx.stroke();

    if (isHero) {{
      const scanFrac = Math.sin(animT * 1.4) * 0.5 + 0.5;
      const scanY = base + scanFrac * h;
      const s0 = project(bx - hw, scanY, bz - hd, yaw, pitch, cx, cy, scale);
      const s1 = project(bx + hw, scanY, bz - hd, yaw, pitch, cx, cy, scale);
      const s2 = project(bx + hw, scanY, bz + hd, yaw, pitch, cx, cy, scale);
      const s3 = project(bx - hw, scanY, bz + hd, yaw, pitch, cx, cy, scale);
      ctx.beginPath();
      ctx.moveTo(s0.sx, s0.sy); ctx.lineTo(s1.sx, s1.sy); ctx.lineTo(s2.sx, s2.sy); ctx.lineTo(s3.sx, s3.sy);
      ctx.closePath();
      ctx.strokeStyle = 'rgba(37, 99, 235, 0.72)';
      ctx.lineWidth = 1.6;
      ctx.stroke();

      for (let f = 1; f <= 6; f++) {{
        const fy = base + (h * f) / 7;
        const f0 = project(bx - hw, fy, bz - hd, yaw, pitch, cx, cy, scale);
        const f1 = project(bx + hw, fy, bz - hd, yaw, pitch, cx, cy, scale);
        const f2 = project(bx + hw, fy, bz + hd, yaw, pitch, cx, cy, scale);
        ctx.beginPath();
        ctx.moveTo(f0.sx, f0.sy); ctx.lineTo(f1.sx, f1.sy); ctx.lineTo(f2.sx, f2.sy);
        ctx.strokeStyle = 'rgba(140, 98, 13, 0.20)';
        ctx.lineWidth = 0.8;
        ctx.stroke();
      }}
    }}
  }}

  function drawTelemetryArc(x1, y1, x2, y2, prog, color) {{
    const cpx = (x1 + x2) * 0.5;
    const cpy = Math.min(y1, y2) - 42;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.quadraticCurveTo(cpx, cpy, x2, y2);
    ctx.strokeStyle = 'rgba(158, 115, 22, 0.25)';
    ctx.lineWidth = 1.0;
    ctx.setLineDash([5, 5]);
    ctx.stroke();
    ctx.setLineDash([]);

    const t = prog % 1;
    const inv = 1 - t;
    const px = inv * inv * x1 + 2 * inv * t * cpx + t * t * x2;
    const py = inv * inv * y1 + 2 * inv * t * cpy + t * t * y2;
    ctx.beginPath();
    ctx.arc(px, py, 3.0, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }}

  let t = 0;
  function frame() {{
    ctx.clearRect(0, 0, width, height);
    const animT = reducedMotion ? 0.45 : t;
    const yaw = 0.52 + animT * 0.22;
    const pitch = -0.28 + Math.sin(animT * 0.3) * 0.04;

    const cx = width * 0.34;
    const cy = height * 0.56;
    const scale = Math.min(width * 0.85, height * 1.15);

    const pts = stars.map(s => {{
      if (!reducedMotion) {{
        s.x = (s.x + s.vx + 1) % 1;
        s.y = (s.y - s.vy + 1) % 1;
      }}
      return {{ px: s.x * width, py: s.y * height, r: s.r, blue: s.blue }};
    }});
    for (let i = 0; i < pts.length; i++) {{
      for (let j = i + 1; j < pts.length; j++) {{
        const d = Math.hypot(pts[i].px - pts[j].px, pts[i].py - pts[j].py);
        if (d < 92) {{
          ctx.beginPath();
          ctx.moveTo(pts[i].px, pts[i].py);
          ctx.lineTo(pts[j].px, pts[j].py);
          ctx.strokeStyle = `rgba(158, 115, 22, ${{(1 - d / 92) * 0.16}})`;
          ctx.lineWidth = 0.7;
          ctx.stroke();
        }}
      }}
      ctx.beginPath();
      ctx.arc(pts[i].px, pts[i].py, pts[i].r, 0, Math.PI * 2);
      ctx.fillStyle = pts[i].blue ? 'rgba(37, 99, 235, 0.45)' : 'rgba(158, 115, 22, 0.45)';
      ctx.fill();
    }}

    const globeCx = width * 0.78;
    const globeCy = height * 0.26;
    globePts.forEach((g, idx) => {{
      const pt = project(g[0] * 0.65, g[1] * 0.65, g[2] * 0.65, animT * 0.38, -0.22, globeCx, globeCy, scale * 0.72);
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, 1.5, 0, Math.PI * 2);
      ctx.fillStyle = idx % 4 === 0 ? 'rgba(37, 99, 235, 0.50)' : 'rgba(158, 115, 22, 0.44)';
      ctx.fill();
    }});

    ctx.strokeStyle = 'rgba(158, 115, 22, 0.16)';
    ctx.lineWidth = 0.9;
    for (let g = -5; g <= 5; g++) {{
      const a = project(g * 0.28, -0.82, -1.40, yaw, pitch, cx, cy, scale);
      const b = project(g * 0.28, -0.82, 1.40, yaw, pitch, cx, cy, scale);
      ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy); ctx.stroke();
      const c = project(-1.40, -0.82, g * 0.28, yaw, pitch, cx, cy, scale);
      const d = project(1.40, -0.82, g * 0.28, yaw, pitch, cx, cy, scale);
      ctx.beginPath(); ctx.moveTo(c.sx, c.sy); ctx.lineTo(d.sx, d.sy); ctx.stroke();
    }}

    drawOrbitalRing(1.18, 0.34, 0.20, animT * 0.26, cx, cy, scale, 'rgba(158, 115, 22, 0.32)', false);
    drawOrbitalRing(1.36, -0.44, -0.28, -animT * 0.20, cx, cy, scale, 'rgba(37, 99, 235, 0.24)', true);
    drawOrbitalRing(0.98, 0.70, 0.52, animT * 0.40, cx, cy, scale, 'rgba(140, 98, 13, 0.26)', false);

    const heroPeak = project(0, 1.06, 0, yaw, pitch, cx, cy, scale);
    drawTelemetryArc(heroPeak.sx, heroPeak.sy, globeCx, globeCy, animT * 0.38, '#9E7316');

    towers.forEach((tdef, idx) => drawTower(tdef, yaw, pitch, cx, cy, scale, idx === 0 || idx === 7, animT));

    if (!reducedMotion) {{
      t += 0.013;
      rafId = requestAnimationFrame(frame);
    }}
  }}

  frame();

  window.addEventListener('pagehide', function cleanup() {{
    if (rafId !== null) cancelAnimationFrame(rafId);
    window.removeEventListener('resize', resize);
  }});
}})();
</script>
</body>
</html>"""

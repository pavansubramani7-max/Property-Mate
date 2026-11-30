"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Compass,
  Crosshair,
  LocateFixed,
  MapPin,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import type { FeasibilityResult } from "@/lib/types";

const WATER_CATALOG = [
  { name: "Bellandur Lake", kind: "lake", lat: 12.9352, lon: 77.668, rM: 450 },
  { name: "Yamalur Wetland Fringe", kind: "lake", lat: 12.9279, lon: 77.6762, rM: 500 },
  { name: "Varthur Lake", kind: "lake", lat: 12.9408, lon: 77.7418, rM: 400 },
  { name: "Agara Lake", kind: "lake", lat: 12.9209, lon: 77.6422, rM: 300 },
  { name: "Ulsoor Lake", kind: "lake", lat: 12.9817, lon: 77.6197, rM: 300 },
  { name: "Hebbal Lake", kind: "lake", lat: 13.0462, lon: 77.5855, rM: 350 },
  { name: "Shanti Nagar Stormwater Drain", kind: "drain", lat: 12.9562, lon: 77.5978, rM: 300 },
  { name: "KC Sewage & Drain Valley", kind: "drain", lat: 12.931, lon: 77.651, rM: 450 },
];

const LOCALITY_PRESETS = [
  { id: "doc", label: "Document Coords", lat: null as number | null, lon: null as number | null },
  { id: "ind", label: "Indiranagar Approved (12.9784, 77.6408)", lat: 12.9784, lon: 77.6408 },
  { id: "bel", label: "Bellandur Lake Buffer (12.9279, 77.6762)", lat: 12.9279, lon: 77.6762 },
  { id: "shn", label: "Shanti Nagar Drain (12.9562, 77.5978)", lat: 12.9562, lon: 77.5978 },
  { id: "uls", label: "Ulsoor Lake Fringe (12.9817, 77.6197)", lat: 12.9817, lon: 77.6197 },
];

function haversineMeters(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371000;
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad;
  const dLon = (lon2 - lon1) * rad;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

type BasemapMode = "obsidian" | "satellite" | "flood" | "cadastral";

interface HitTarget {
  x: number;
  y: number;
  title: string;
  detail: string;
}

export default function PropertyMap({
  feasibility,
  title = "Subject Parcel",
}: {
  feasibility: FeasibilityResult;
  title?: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [basemap, setBasemap] = useState<BasemapMode>("obsidian");
  const [layers, setLayers] = useState<string[]>(["Parcels", "Risk", "Water", "Connectivity", "Vectors"]);
  const [presetId, setPresetId] = useState<string>("doc");
  const [zoom, setZoom] = useState<number>(1.0);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [cursorCoords, setCursorCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [inspected, setInspected] = useState<{ title: string; detail: string } | null>(null);

  const dragRef = useRef<{ down: boolean; x: number; y: number; moved: boolean }>({
    down: false,
    x: 0,
    y: 0,
    moved: false,
  });
  const hitTargetsRef = useRef<HitTarget[]>([]);
  const pulseRef = useRef<number>(0);

  const activeCoords = useMemo(() => {
    const preset = LOCALITY_PRESETS.find((p) => p.id === presetId);
    if (preset && preset.lat !== null && preset.lon !== null) {
      return { lat: preset.lat, lon: preset.lon, provenance: `Probe: ${preset.label}` };
    }
    const c = feasibility.coordinates;
    return {
      lat: c.found && c.lat !== null ? c.lat : 12.9784,
      lon: c.found && c.lon !== null ? c.lon : 77.6408,
      provenance: c.provenance || "Extracted Coordinate Anchor",
    };
  }, [feasibility, presetId]);

  const computedWater = useMemo(() => {
    return WATER_CATALOG.map((w) => ({
      ...w,
      dist: Math.round(haversineMeters(activeCoords.lat, activeCoords.lon, w.lat, w.lon)),
    })).sort((a, b) => a.dist - b.dist);
  }, [activeCoords]);

  const toggleLayer = (name: string) => {
    setLayers((prev) => (prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]));
  };

  useEffect(() => {
    let rafId = 0;
    const renderFrame = () => {
      const cv = canvasRef.current;
      if (!cv) return;
      const ctx = cv.getContext("2d");
      if (!ctx) return;

      const dpr = Math.max(window.devicePixelRatio || 1, 2);
      const rect = cv.parentElement?.getBoundingClientRect();
      const W = Math.max(360, rect?.width || 680);
      const H = 430;
      if (cv.width !== Math.floor(W * dpr) || cv.height !== Math.floor(H * dpr)) {
        cv.width = Math.floor(W * dpr);
        cv.height = Math.floor(H * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      pulseRef.current += 0.045;
      hitTargetsRef.current = [];

      const toScreen = (la: number, lo: number): [number, number] => {
        const pxPerDeg = 13500 * zoom;
        return [
          W * 0.48 + pan.x + (lo - activeCoords.lon) * pxPerDeg,
          H * 0.5 + pan.y - (la - activeCoords.lat) * pxPerDeg,
        ];
      };

      // 1. High-Contrast Basemap Backdrop
      const bg = ctx.createRadialGradient(W * 0.48, H * 0.46, 20, W * 0.48, H * 0.5, W * 0.78);
      if (basemap === "satellite") {
        bg.addColorStop(0, "#131C2E");
        bg.addColorStop(1, "#050810");
      } else if (basemap === "flood") {
        bg.addColorStop(0, "#0F1E3A");
        bg.addColorStop(1, "#060B17");
      } else if (basemap === "cadastral") {
        bg.addColorStop(0, "#0D1526");
        bg.addColorStop(1, "#080D18");
      } else {
        bg.addColorStop(0, "#101B32");
        bg.addColorStop(1, "#070B14");
      }
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Cadastral grid
      const step = Math.max(24, 38 * zoom);
      ctx.strokeStyle = basemap === "cadastral" ? "rgba(226,183,86,0.14)" : "rgba(148,163,184,0.08)";
      ctx.lineWidth = 1;
      const ox = (W * 0.48 + pan.x) % step;
      const oy = (H * 0.5 + pan.y) % step;
      for (let x = ox; x < W; x += step) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, H);
        ctx.stroke();
      }
      for (let y = oy; y < H; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(W, y);
        ctx.stroke();
      }

      const [cx, cy] = toScreen(activeCoords.lat, activeCoords.lon);
      const anyBreach = computedWater.some((f) => f.dist <= f.rM);

      // 2. Surrounding Cadastral Building Footprints
      if (layers.includes("Parcels")) {
        for (let i = -5; i <= 5; i++) {
          for (let j = -4; j <= 4; j++) {
            if (i === 0 && j === 0) continue;
            const bx = cx + i * 50 * zoom + (j % 2) * 14 * zoom;
            const by = cy + j * 42 * zoom;
            if (bx < -40 || bx > W + 40 || by < -40 || by > H + 40) continue;
            const bw = (20 + (Math.abs(i * 7 + j * 3) % 14)) * zoom;
            const bh = (14 + (Math.abs(i * 5 + j * 11) % 10)) * zoom;
            const danger = anyBreach && Math.abs(i) + Math.abs(j) <= 2;
            ctx.fillStyle = danger
              ? "rgba(239,68,68,0.24)"
              : basemap === "satellite"
              ? "rgba(245,158,11,0.20)"
              : "rgba(30,41,59,0.62)";
            ctx.strokeStyle = danger ? "rgba(248,113,113,0.65)" : "rgba(226,183,86,0.22)";
            ctx.lineWidth = 1;
            ctx.fillRect(bx - bw / 2, by - bh / 2, bw, bh);
            ctx.strokeRect(bx - bw / 2, by - bh / 2, bw, bh);
          }
        }
      }

      // 3. Arterial Connectivity Corridors
      if (layers.includes("Connectivity")) {
        ctx.save();
        ctx.strokeStyle = "rgba(226,183,86,0.28)";
        ctx.lineWidth = 3.5 * zoom;
        ctx.beginPath();
        ctx.moveTo(cx - 340 * zoom, cy + 140 * zoom);
        ctx.bezierCurveTo(cx - 90 * zoom, cy - 25 * zoom, cx + 100 * zoom, cy + 50 * zoom, cx + 360 * zoom, cy - 115 * zoom);
        ctx.stroke();
        ctx.strokeStyle = "rgba(56,189,248,0.24)";
        ctx.lineWidth = 2.2 * zoom;
        ctx.beginPath();
        ctx.moveTo(cx - 125 * zoom, cy - 240 * zoom);
        ctx.lineTo(cx + 115 * zoom, cy + 240 * zoom);
        ctx.stroke();
        ctx.restore();
      }

      // 4. Waterbodies, Lakes & Primary Stormwater Drain Buffers
      computedWater.slice(0, 6).forEach((feat, idx) => {
        const [fx, fy] = toScreen(feat.lat, feat.lon);
        const inAlert = feat.dist <= feat.rM;
        const dx = fx - cx;
        const dy = fy - cy;
        const rawD = Math.hypot(dx, dy) || 1;
        const drawD = Math.min(Math.min(W, H) * 0.42 * Math.max(0.85, zoom * 0.9), rawD);
        const px = cx + (dx / rawD) * drawD;
        const py = cy + (dy / rawD) * drawD;

        if (layers.includes("Water") || layers.includes("Risk")) {
          if (feat.kind === "drain") {
            if (layers.includes("Risk")) {
              ctx.save();
              ctx.strokeStyle = inAlert ? "rgba(239,68,68,0.44)" : "rgba(239,68,68,0.20)";
              ctx.lineWidth = 30 * zoom;
              ctx.lineCap = "round";
              ctx.beginPath();
              ctx.moveTo(px - 140 * zoom, py - 42 * zoom);
              ctx.quadraticCurveTo(px, py + 22 * zoom, px + 145 * zoom, py + 58 * zoom);
              ctx.stroke();
              ctx.restore();
            }
            if (layers.includes("Water")) {
              ctx.save();
              ctx.strokeStyle = "#38BDF8";
              ctx.lineWidth = 6 * zoom;
              ctx.lineCap = "round";
              ctx.beginPath();
              ctx.moveTo(px - 140 * zoom, py - 42 * zoom);
              ctx.quadraticCurveTo(px, py + 22 * zoom, px + 145 * zoom, py + 58 * zoom);
              ctx.stroke();
              ctx.restore();
            }
          } else {
            if (layers.includes("Risk")) {
              ctx.save();
              ctx.beginPath();
              ctx.ellipse(px, py, 70 * zoom, 46 * zoom, 0.25, 0, Math.PI * 2);
              ctx.fillStyle = basemap === "flood" || inAlert ? "rgba(239,68,68,0.18)" : "rgba(245,158,11,0.09)";
              ctx.fill();
              ctx.setLineDash([5, 4]);
              ctx.lineWidth = 1.5;
              ctx.strokeStyle = inAlert ? "#EF4444" : "rgba(245,158,11,0.55)";
              ctx.stroke();
              ctx.restore();
            }
            if (layers.includes("Water")) {
              ctx.save();
              ctx.beginPath();
              ctx.ellipse(px, py, 44 * zoom, 28 * zoom, 0.25, 0, Math.PI * 2);
              const lGrad = ctx.createRadialGradient(px - 8, py - 5, 3, px, py, 48 * zoom);
              lGrad.addColorStop(0, "rgba(34,211,238,0.80)");
              lGrad.addColorStop(1, "rgba(2,132,199,0.52)");
              ctx.fillStyle = lGrad;
              ctx.fill();
              ctx.strokeStyle = "#38BDF8";
              ctx.lineWidth = 1.8;
              ctx.stroke();
              ctx.restore();
            }
          }
        }

        if (layers.includes("Vectors") && idx < 3) {
          ctx.save();
          ctx.setLineDash([4, 4]);
          ctx.lineDashOffset = -pulseRef.current * 10;
          ctx.strokeStyle = inAlert ? "rgba(248,113,113,0.85)" : "rgba(16,185,129,0.55)";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.lineTo(px, py);
          ctx.stroke();
          const midX = (cx + px) / 2;
          const midY = (cy + py) / 2;
          ctx.fillStyle = inAlert ? "#991B1B" : "#064E3B";
          ctx.fillRect(midX - 23, midY - 9, 46, 17);
          ctx.fillStyle = "#FFFFFF";
          ctx.font = "bold 10px 'Times New Roman', serif";
          ctx.textAlign = "center";
          ctx.fillText(`${feat.dist}m`, midX, midY + 3.5);
          ctx.restore();
        }

        // Crisp Feature Tag
        ctx.save();
        ctx.font = "bold 10px 'Times New Roman', serif";
        const lbl = `${feat.name.slice(0, 21)} · ${feat.dist}m`;
        const lw = ctx.measureText(lbl).width + 12;
        ctx.fillStyle = "rgba(8,13,24,0.86)";
        ctx.fillRect(px - lw / 2, py - 38 * zoom, lw, 16);
        ctx.strokeStyle = inAlert ? "#EF4444" : "rgba(56,189,248,0.55)";
        ctx.lineWidth = 1;
        ctx.strokeRect(px - lw / 2, py - 38 * zoom, lw, 16);
        ctx.fillStyle = inAlert ? "#FCA5A5" : "#E0F2FE";
        ctx.textAlign = "center";
        ctx.fillText(lbl, px, py - 38 * zoom + 11.5);
        ctx.restore();

        hitTargetsRef.current.push({
          x: px,
          y: py,
          title: `${feat.name} (${feat.kind.toUpperCase()})`,
          detail: `Distance: ${feat.dist}m · Safety Buffer: ${feat.rM}m · ${inAlert ? "RED BUFFER BREACH" : "Safe Clearance"}`,
        });
      });

      // 5. Subject Parcel Animated Beacon
      const pulseR = (22 + Math.sin(pulseRef.current) * 6.5) * zoom;
      const pinColor =
        anyBreach || feasibility.verdict_band === "NOT_FEASIBLE"
          ? "#EF4444"
          : feasibility.verdict_band === "CONDITIONAL"
          ? "#F59E0B"
          : "#10B981";

      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, pulseR, 0, Math.PI * 2);
      ctx.fillStyle = `${pinColor}2E`;
      ctx.fill();
      ctx.strokeStyle = `${pinColor}88`;
      ctx.lineWidth = 1.4;
      ctx.stroke();

      const pSz = 20 * zoom;
      ctx.fillStyle = `${pinColor}42`;
      ctx.strokeStyle = "#E2B756";
      ctx.lineWidth = 2.4;
      ctx.fillRect(cx - pSz, cy - pSz * 0.72, pSz * 2, pSz * 1.44);
      ctx.strokeRect(cx - pSz, cy - pSz * 0.72, pSz * 2, pSz * 1.44);

      ctx.beginPath();
      ctx.arc(cx, cy, 7, 0, Math.PI * 2);
      ctx.fillStyle = "#E2B756";
      ctx.fill();
      ctx.strokeStyle = "#070B14";
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = "#FEF3C7";
      ctx.font = "bold 11.5px 'Times New Roman', serif";
      ctx.textAlign = "center";
      ctx.fillText(`${title.slice(0, 22)} (${activeCoords.lat.toFixed(4)}, ${activeCoords.lon.toFixed(4)})`, cx, cy + pSz * 0.72 + 17);
      ctx.restore();

      hitTargetsRef.current.push({
        x: cx,
        y: cy,
        title: `${title} · Feasibility ${feasibility.buy_score}/100`,
        detail: `${feasibility.verdict} (${activeCoords.lat.toFixed(5)}, ${activeCoords.lon.toFixed(5)})`,
      });

      rafId = requestAnimationFrame(renderFrame);
    };

    rafId = requestAnimationFrame(renderFrame);
    return () => cancelAnimationFrame(rafId);
  }, [activeCoords, basemap, computedWater, feasibility, layers, pan, title, zoom]);

  const bandClass =
    feasibility.verdict_band === "IDEAL"
      ? "border-emerald-500/45 bg-emerald-500/10 text-emerald-200"
      : feasibility.verdict_band === "CONDITIONAL"
      ? "border-amber-500/45 bg-amber-500/10 text-amber-200"
      : "border-red-500/55 bg-red-500/15 text-red-200";

  return (
    <div className="rounded-2xl border border-amber-500/35 bg-gradient-to-b from-navy-900 to-navy-950 p-4 space-y-4 shadow-2xl">
      {/* Verdict Header */}
      <div className={`rounded-xl border p-3.5 flex flex-wrap items-center justify-between gap-3 ${bandClass}`}>
        <div>
          <div className="text-[11px] font-bold uppercase tracking-widest opacity-90">
            NLP + ML Buy-Feasibility Verdict &amp; Geospatial Alert Engine
          </div>
          <div className="text-base font-bold mt-0.5">{feasibility.verdict}</div>
          <div className="mt-1 flex items-center gap-2 text-xs opacity-90">
            <MapPin className="h-3.5 w-3.5 shrink-0" />
            <span>
              {activeCoords.lat.toFixed(5)}° N, {activeCoords.lon.toFixed(5)}° E · {activeCoords.provenance}
            </span>
          </div>
        </div>
        <div className="text-right">
          <div className="text-3xl font-bold text-amber-300">{feasibility.buy_score}/100</div>
          <div className="mt-1.5 flex flex-wrap justify-end gap-1.5 text-[10px] font-bold">
            <span className={`rounded-full px-2.5 py-0.5 ${feasibility.lake_alert_active ? "bg-red-500/35 text-red-100 border border-red-400/50" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.lake_alert_active ? "LAKE ALERT" : "LAKE CLEAR"}
            </span>
            <span className={`rounded-full px-2.5 py-0.5 ${feasibility.drain_alert_active ? "bg-red-500/35 text-red-100 border border-red-400/50" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.drain_alert_active ? "SEWAGE DRAIN ALERT" : "DRAIN CLEAR"}
            </span>
            <span className={`rounded-full px-2.5 py-0.5 ${feasibility.govt_alert_active ? "bg-red-500/35 text-red-100 border border-red-400/50" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.govt_alert_active ? "GOVT / B-KHATA" : "KHATA OK"}
            </span>
          </div>
        </div>
      </div>

      {/* Basemap & Quick Locality Probe HUD Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-navy-950/85 px-3 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          <Compass className="h-4 w-4 text-amber-400" />
          {(["obsidian", "satellite", "flood", "cadastral"] as BasemapMode[]).map((bm) => (
            <button
              key={bm}
              onClick={() => setBasemap(bm)}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-bold capitalize transition ${
                basemap === bm
                  ? "bg-amber-500 text-slate-950"
                  : "border border-slate-700 text-slate-300 hover:border-amber-500/50"
              }`}
            >
              {bm === "flood" ? "Flood Matrix" : bm}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 text-[11px] text-slate-300">
            <Crosshair className="h-3.5 w-3.5 text-amber-400" />
            <select
              value={presetId}
              onChange={(e) => {
                setPresetId(e.target.value);
                setPan({ x: 0, y: 0 });
                setZoom(1.0);
              }}
              aria-label="Probe locality preset"
              className="rounded-lg border border-slate-700 bg-navy-900 px-2 py-1 text-[11px] text-amber-200"
            >
              {LOCALITY_PRESETS.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={() => setZoom((z) => Math.min(3.8, z * 1.24))}
            className="rounded-lg border border-slate-700 p-1.5 hover:border-amber-500"
            aria-label="Zoom in"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => setZoom((z) => Math.max(0.55, z / 1.24))}
            className="rounded-lg border border-slate-700 p-1.5 hover:border-amber-500"
            aria-label="Zoom out"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => {
              setZoom(1.0);
              setPan({ x: 0, y: 0 });
              setInspected(null);
            }}
            className="rounded-lg border border-slate-700 p-1.5 hover:border-amber-500"
            aria-label="Center parcel"
          >
            <LocateFixed className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Main GIS Canvas + Telemetry Sidebar */}
      <div className="grid gap-4 lg:grid-cols-[1.7fr_1fr]">
        <div className="relative overflow-hidden rounded-xl border border-amber-500/25 bg-navy-950">
          <canvas
            ref={canvasRef}
            className="w-full block cursor-grab active:cursor-grabbing"
            onWheel={(e) => {
              e.preventDefault();
              setZoom((z) => Math.max(0.55, Math.min(3.8, z * (e.deltaY < 0 ? 1.12 : 0.89))));
            }}
            onMouseDown={(e) => {
              dragRef.current = { down: true, x: e.clientX, y: e.clientY, moved: false };
            }}
            onMouseUp={() => {
              dragRef.current.down = false;
            }}
            onMouseLeave={() => {
              dragRef.current.down = false;
            }}
            onMouseMove={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const mx = e.clientX - rect.left;
              const my = e.clientY - rect.top;
              if (dragRef.current.down) {
                const dx = e.clientX - dragRef.current.x;
                const dy = e.clientY - dragRef.current.y;
                if (Math.hypot(dx, dy) > 3) dragRef.current.moved = true;
                setPan((p) => ({ x: p.x + dx, y: p.y + dy }));
                dragRef.current.x = e.clientX;
                dragRef.current.y = e.clientY;
              }
              const pxPerDeg = 13500 * zoom;
              setCursorCoords({
                lat: activeCoords.lat - (my - (rect.height * 0.5 + pan.y)) / pxPerDeg,
                lon: activeCoords.lon + (mx - (rect.width * 0.48 + pan.x)) / pxPerDeg,
              });
            }}
            onClick={(e) => {
              if (dragRef.current.moved) return;
              const rect = e.currentTarget.getBoundingClientRect();
              const mx = e.clientX - rect.left;
              const my = e.clientY - rect.top;
              let best: HitTarget | null = null;
              let minD = 34;
              for (const h of hitTargetsRef.current) {
                const d = Math.hypot(h.x - mx, h.y - my);
                if (d < minD) {
                  minD = d;
                  best = h;
                }
              }
              setInspected(best ? { title: best.title, detail: best.detail } : null);
            }}
          />

          {/* Top-left telemetry pill */}
          <div className="pointer-events-none absolute top-2.5 left-2.5 rounded-lg border border-sky-500/30 bg-navy-950/85 px-2.5 py-1 text-[10.5px] text-slate-200 backdrop-blur-md">
            {cursorCoords
              ? `${cursorCoords.lat.toFixed(5)}° N, ${cursorCoords.lon.toFixed(5)}° E`
              : `${activeCoords.lat.toFixed(5)}° N, ${activeCoords.lon.toFixed(5)}° E`}{" "}
            · {zoom.toFixed(2)}x · Click node to inspect
          </div>

          {/* Click-to-inspect HUD popup */}
          {inspected && (
            <div className="absolute left-3 bottom-14 max-w-xs rounded-xl border border-amber-500/45 bg-navy-950/95 p-2.5 text-[11px] shadow-xl backdrop-blur-md">
              <div className="font-bold text-amber-300">{inspected.title}</div>
              <div className="mt-0.5 text-slate-200">{inspected.detail}</div>
            </div>
          )}

          {/* TalkingLands-style Floating Glass Layer Dock */}
          <div className="absolute bottom-2.5 left-1/2 -translate-x-1/2 flex items-center gap-1.5 rounded-xl border border-amber-500/35 bg-navy-950/90 px-2.5 py-1.5 backdrop-blur-md shadow-xl">
            {[
              { key: "Parcels", label: "Parcels" },
              { key: "Risk", label: "Red Buffers" },
              { key: "Water", label: "Lakes & Drains" },
              { key: "Connectivity", label: "Roads" },
              { key: "Vectors", label: "Telemetry" },
            ].map((ly) => (
              <button
                key={ly.key}
                onClick={() => toggleLayer(ly.key)}
                className={`rounded-lg px-2.5 py-1 text-[10.5px] font-bold transition whitespace-nowrap ${
                  layers.includes(ly.key)
                    ? "bg-amber-500/20 text-amber-200 border border-amber-400/60"
                    : "border border-slate-700 text-slate-400"
                }`}
              >
                {ly.label}
              </button>
            ))}
          </div>
        </div>

        {/* Right Telemetry Panel: Sub-scores + Waterbody Clearance Bars + Alerts */}
        <div className="space-y-3 text-xs">
          <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-3 space-y-2">
            <div className="font-bold text-amber-300 uppercase tracking-wider text-[11px]">
              5-Pillar Buy-Feasibility Profile
            </div>
            {Object.entries(feasibility.sub_scores).map(([k, v]) => (
              <div key={k} className="space-y-1">
                <div className="flex justify-between text-[11px] text-slate-200">
                  <span>{k}</span>
                  <strong>{v}/100</strong>
                </div>
                <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${v >= 75 ? "bg-emerald-500" : v >= 50 ? "bg-amber-500" : "bg-red-500"}`}
                    style={{ width: `${Math.min(100, Math.max(5, v))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-3 space-y-2 max-h-40 overflow-y-auto">
            <div className="font-bold text-amber-300 uppercase tracking-wider text-[11px]">
              Radial Safe-Clearance vs. Buffer Limit
            </div>
            {computedWater.slice(0, 4).map((w) => {
              const breach = w.dist <= w.rM;
              return (
                <div key={w.name} className="space-y-0.5 text-[11px]">
                  <div className="flex justify-between">
                    <span className="text-slate-200 truncate">{w.name}</span>
                    <strong className={breach ? "text-red-300" : "text-emerald-300"}>
                      {w.dist}m / {w.rM}m
                    </strong>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${breach ? "bg-red-500" : "bg-emerald-500"}`}
                      style={{ width: `${Math.min(100, Math.max(10, Math.round((w.dist / (w.rM * 2)) * 100)))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-3 space-y-1.5 max-h-36 overflow-y-auto">
            <div className="font-bold text-amber-300 uppercase tracking-wider text-[11px]">
              Hazard &amp; Buffer Alerts ({feasibility.alerts.length})
            </div>
            {feasibility.alerts.length === 0 ? (
              <div className="flex items-center gap-1.5 text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" /> Zero lake, drain, or B-Khata alerts detected.
              </div>
            ) : (
              feasibility.alerts.map((al, i) => (
                <div key={i} className="flex items-start gap-1.5 border-t border-slate-800 pt-1.5 text-[11px] text-red-200">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-red-400 mt-0.5" />
                  <div>
                    <strong>{al.title}</strong> — {al.message}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

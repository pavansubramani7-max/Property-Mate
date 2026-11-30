"use client";

import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Compass, Layers, MapPin } from "lucide-react";
import type { FeasibilityResult } from "@/lib/types";

const WATER_CATALOG = [
  { name: "Bellandur Lake", kind: "lake", lat: 12.9352, lon: 77.668, r: 0.45 },
  { name: "Yamalur Wetland", kind: "lake", lat: 12.9279, lon: 77.6762, r: 0.5 },
  { name: "Varthur Lake", kind: "lake", lat: 12.9408, lon: 77.7418, r: 0.4 },
  { name: "Agara Lake", kind: "lake", lat: 12.9209, lon: 77.6422, r: 0.3 },
  { name: "Ulsoor Lake", kind: "lake", lat: 12.9817, lon: 77.6197, r: 0.3 },
  { name: "Hebbal Lake", kind: "lake", lat: 13.0462, lon: 77.5855, r: 0.35 },
  { name: "Shanti Nagar Drain", kind: "drain", lat: 12.9562, lon: 77.5978, r: 0.3 },
  { name: "KC Sewage Valley", kind: "drain", lat: 12.931, lon: 77.651, r: 0.45 },
];

export default function PropertyMap({
  feasibility,
  title = "Subject Parcel",
}: {
  feasibility: FeasibilityResult;
  title?: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [layers, setLayers] = useState<string[]>(["Risk", "Boundary", "Connectivity", "Utility"]);

  const toggleLayer = (name: string) => {
    setLayers((prev) => (prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]));
  };

  useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;

    const w = (cv.width = cv.parentElement?.clientWidth ? Math.max(320, cv.parentElement.clientWidth) : 640);
    const h = (cv.height = 380);

    const coords = feasibility.coordinates;
    const clat = coords.found && coords.lat !== null ? coords.lat : 12.96;
    const clon = coords.found && coords.lon !== null ? coords.lon : 77.64;

    const spanLat = 0.055;
    const spanLon = 0.075;
    const toPx = (la: number, lo: number): [number, number] => [
      w / 2 + ((lo - clon) / spanLon) * w,
      h / 2 - ((la - clat) / spanLat) * h,
    ];

    const bg = ctx.createRadialGradient(w * 0.5, h * 0.45, 20, w * 0.5, h * 0.5, w * 0.72);
    bg.addColorStop(0, "#0F172A");
    bg.addColorStop(1, "#060911");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Subtle cadastral grid
    ctx.strokeStyle = "rgba(148,163,184,0.08)";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 38) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += 38) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Connectivity roads
    if (layers.includes("Connectivity")) {
      ctx.strokeStyle = "rgba(226,183,86,0.22)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(0, h * 0.25);
      ctx.lineTo(w, h * 0.72);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(w * 0.22, 0);
      ctx.lineTo(w * 0.78, h);
      ctx.stroke();
    }

    // Drains & Sewage buffer corridors
    if (layers.includes("Utility") || layers.includes("Risk")) {
      const [dx1, dy1] = toPx(12.9562, 77.58);
      const [dx2, dy2] = toPx(12.9562, 77.61);
      const [dx3, dy3] = toPx(12.9279, 77.6762);
      const [dx4, dy4] = toPx(12.9408, 77.7418);
      ctx.lineCap = "round";
      ctx.strokeStyle = "rgba(239,68,68,0.28)";
      ctx.lineWidth = 18;
      ctx.beginPath();
      ctx.moveTo(dx1, dy1);
      ctx.lineTo(dx2, dy2);
      ctx.lineTo(dx3, dy3);
      ctx.lineTo(dx4, dy4);
      ctx.stroke();

      ctx.strokeStyle = "#38BDF8";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(dx1, dy1);
      ctx.lineTo(dx2, dy2);
      ctx.lineTo(dx3, dy3);
      ctx.lineTo(dx4, dy4);
      ctx.stroke();
    }

    // Lakes & danger buffer zones
    WATER_CATALOG.forEach((f) => {
      const [fx, fy] = toPx(f.lat, f.lon);
      if (fx < -80 || fx > w + 80 || fy < -80 || fy > h + 80) return;
      if (f.kind === "lake") {
        if (layers.includes("Risk")) {
          ctx.beginPath();
          ctx.arc(fx, fy, 40, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(239,68,68,0.14)";
          ctx.fill();
          ctx.setLineDash([4, 4]);
          ctx.strokeStyle = "rgba(239,68,68,0.55)";
          ctx.lineWidth = 1.4;
          ctx.stroke();
          ctx.setLineDash([]);
        }
        ctx.beginPath();
        ctx.ellipse(fx, fy, 20, 13, 0.25, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(14,165,233,0.48)";
        ctx.fill();
        ctx.strokeStyle = "#38BDF8";
        ctx.lineWidth = 1.4;
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.arc(fx, fy, 7, 0, Math.PI * 2);
        ctx.fillStyle = "#EF4444";
        ctx.fill();
      }
      ctx.fillStyle = "#CBD5E1";
      ctx.font = "11px 'Times New Roman', Times, serif";
      ctx.fillText(f.name, fx + 12, fy - 4);
    });

    // Subject parcel boundary + beacon
    const [px, py] = toPx(clat, clon);
    const pinColor =
      feasibility.verdict_band === "IDEAL"
        ? "#10B981"
        : feasibility.verdict_band === "CONDITIONAL"
        ? "#F59E0B"
        : "#EF4444";

    if (layers.includes("Boundary")) {
      ctx.fillStyle = "rgba(226,183,86,0.22)";
      ctx.strokeStyle = "#E2B756";
      ctx.lineWidth = 2;
      ctx.fillRect(px - 15, py - 15, 30, 30);
      ctx.strokeRect(px - 15, py - 15, 30, 30);
    }

    ctx.beginPath();
    ctx.arc(px, py, 20, 0, Math.PI * 2);
    ctx.fillStyle = `${pinColor}30`;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(px, py, 8, 0, Math.PI * 2);
    ctx.fillStyle = pinColor;
    ctx.fill();
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = "#FFFFFF";
    ctx.font = "bold 12px 'Times New Roman', Times, serif";
    ctx.fillText(title.slice(0, 28), px + 14, py + 4);
  }, [feasibility, layers, title]);

  const bandClass =
    feasibility.verdict_band === "IDEAL"
      ? "border-emerald-500/45 bg-emerald-500/10 text-emerald-200"
      : feasibility.verdict_band === "CONDITIONAL"
      ? "border-amber-500/45 bg-amber-500/10 text-amber-200"
      : "border-red-500/50 bg-red-500/15 text-red-200";

  return (
    <div className="rounded-2xl border border-amber-500/25 bg-navy-950/90 p-4 space-y-4">
      {/* Buy-Feasibility Verdict Header */}
      <div className={`rounded-xl border p-3.5 flex flex-wrap items-center justify-between gap-3 ${bandClass}`}>
        <div>
          <div className="text-[11px] font-bold uppercase tracking-widest opacity-85">
            NLP + ML Buy-Feasibility Score &amp; Geospatial Verdict
          </div>
          <div className="text-base font-bold mt-0.5">{feasibility.verdict}</div>
          <div className="mt-1 flex items-center gap-2 text-xs opacity-90">
            <MapPin className="h-3.5 w-3.5" />
            {feasibility.coordinates.found && feasibility.coordinates.lat !== null
              ? `${feasibility.coordinates.lat.toFixed(4)}° N, ${feasibility.coordinates.lon?.toFixed(4)}° E (${feasibility.coordinates.provenance})`
              : "No explicit Lat/Lon extracted from documents"}
          </div>
        </div>
        <div className="text-right">
          <div className="text-3xl font-bold text-amber-300">{feasibility.buy_score}/100</div>
          <div className="mt-1 flex flex-wrap justify-end gap-1.5 text-[10px] font-bold">
            <span className={`rounded-full px-2 py-0.5 ${feasibility.lake_alert_active ? "bg-red-500/30 text-red-200" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.lake_alert_active ? "LAKE ALERT" : "LAKE CLEAR"}
            </span>
            <span className={`rounded-full px-2 py-0.5 ${feasibility.drain_alert_active ? "bg-red-500/30 text-red-200" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.drain_alert_active ? "SEWAGE DRAIN ALERT" : "DRAIN CLEAR"}
            </span>
            <span className={`rounded-full px-2 py-0.5 ${feasibility.govt_alert_active ? "bg-red-500/30 text-red-200" : "bg-emerald-500/25 text-emerald-200"}`}>
              {feasibility.govt_alert_active ? "GOVT / B-KHATA" : "KHATA OK"}
            </span>
          </div>
        </div>
      </div>

      {/* Overlay Controls + Map Canvas + Alert Sidebar */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="inline-flex items-center gap-1.5 font-bold text-amber-300">
          <Compass className="h-4 w-4" /> Geospatial Property, Lake &amp; Primary Drain Buffer Map
        </span>
        <div className="flex flex-wrap items-center gap-1.5">
          <Layers className="h-3.5 w-3.5 text-slate-400" />
          {["Risk", "Boundary", "Connectivity", "Utility"].map((ly) => (
            <button
              key={ly}
              onClick={() => toggleLayer(ly)}
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition ${
                layers.includes(ly)
                  ? "bg-amber-500 text-slate-950"
                  : "border border-slate-700 text-slate-400"
              }`}
            >
              {ly}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <div className="overflow-hidden rounded-xl border border-slate-800">
          <canvas ref={canvasRef} className="w-full block" />
        </div>

        <div className="space-y-3 text-xs">
          <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-3 space-y-2">
            <div className="font-bold text-amber-300 uppercase tracking-wider text-[11px]">
              Evaluation Sub-Scores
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

          <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-3 space-y-1.5 max-h-44 overflow-y-auto">
            <div className="font-bold text-amber-300 uppercase tracking-wider text-[11px]">
              Hazard &amp; Buffer Alerts ({feasibility.alerts.length})
            </div>
            {feasibility.alerts.length === 0 ? (
              <div className="flex items-center gap-1.5 text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" /> No lake, drain, or B-Khata hazards detected.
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

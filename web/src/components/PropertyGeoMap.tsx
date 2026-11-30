"use client";

import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, Compass, Info, LocateFixed, MapPin, ZoomIn, ZoomOut } from "lucide-react";
import type { GeospatialResult } from "@/lib/types";

export default function PropertyGeoMap({
  geospatial,
  title = "Property Location",
}: {
  geospatial: GeospatialResult;
  title?: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [zoom, setZoom] = useState<number>(1.0);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const dragRef = useRef<{ down: boolean; x: number; y: number }>({ down: false, x: 0, y: 0 });

  const coords = geospatial.coordinates;
  const hasPoint = Boolean(coords.found && coords.lat !== null && coords.lon !== null);
  const plat = hasPoint ? Number(coords.lat) : 12.9716;
  const plon = hasPoint ? Number(coords.lon) : 77.5946;
  const isCandidateUnverified = (coords.validation_status || "").includes("UNVERIFIED");

  useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;

    const dpr = Math.max(window.devicePixelRatio || 1, 2);
    const rect = cv.parentElement?.getBoundingClientRect();
    const W = Math.max(360, rect?.width || 640);
    const H = 380;
    if (cv.width !== Math.floor(W * dpr) || cv.height !== Math.floor(H * dpr)) {
      cv.width = Math.floor(W * dpr);
      cv.height = Math.floor(H * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Pure white / warm alabaster map canvas
    ctx.fillStyle = "#F8FAFC";
    ctx.fillRect(0, 0, W, H);

    // Grid lines
    const step = Math.max(24, 42 * zoom);
    ctx.strokeStyle = "#E2E8F0";
    ctx.lineWidth = 1;
    const ox = (W * 0.5 + pan.x) % step;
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

    const cx = W * 0.5 + pan.x;
    const cy = H * 0.5 + pan.y;

    if (!geospatial.gis_available || !hasPoint) {
      ctx.fillStyle = "#475569";
      ctx.font = "bold 13px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(
        !geospatial.gis_available
          ? "External GIS Provider Unavailable — Manual FMB / KGIS Survey Required"
          : `${coords.validation_status}: ${coords.warning || "Coordinates unavailable"}`,
        W / 2,
        H / 2
      );
      return;
    }

    const pxPerDeg = 14000 * zoom;
    geospatial.geospatial_findings.slice(0, 6).forEach((feat) => {
      if (feat.lat === undefined || feat.lon === undefined) return;
      const fx = cx + (feat.lon - plon) * pxPerDeg;
      const fy = cy - (feat.lat - plat) * pxPerDeg;
      const dx = fx - cx;
      const dy = fy - cy;
      const rawD = Math.hypot(dx, dy) || 1;
      const drawD = Math.min(Math.min(W, H) * 0.41 * Math.max(0.85, zoom * 0.9), rawD);
      const px = cx + (dx / rawD) * drawD;
      const py = cy + (dy / rawD) * drawD;

      const isDrainOrWater = ["lake", "stormwater_drain", "sewage_infrastructure", "flood_zone", "waterbody"].includes(
        feat.feature_kind
      );
      if (isDrainOrWater) {
        if (feat.within_screening_band) {
          ctx.beginPath();
          ctx.arc(px, py, 34 * zoom, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(185, 28, 28, 0.12)";
          ctx.fill();
          ctx.setLineDash([4, 3]);
          ctx.strokeStyle = "#B91C1C";
          ctx.lineWidth = 1.4;
          ctx.stroke();
          ctx.setLineDash([]);
        }
        ctx.beginPath();
        ctx.arc(px, py, 14 * zoom, 0, Math.PI * 2);
        ctx.fillStyle = feat.feature_kind === "stormwater_drain" ? "#0284C7" : "#0EA5E9";
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(px, py, 8 * zoom, 0, Math.PI * 2);
        ctx.fillStyle = "#64748B";
        ctx.fill();
      }

      // Vector line + distance label
      ctx.save();
      ctx.setLineDash([3, 3]);
      ctx.strokeStyle = feat.within_screening_band ? "#B91C1C" : "#64748B";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(px, py);
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = "#0F172A";
      ctx.font = "600 11px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(
        `${feat.feature_name.slice(0, 24)} (${feat.distance_meters ?? "?"}m)`,
        px,
        py - 18 * zoom
      );
    });

    // Candidate Property Marker
    ctx.beginPath();
    ctx.arc(cx, cy, 18, 0, Math.PI * 2);
    ctx.fillStyle = isCandidateUnverified ? "rgba(180, 83, 9, 0.16)" : "rgba(158, 115, 22, 0.18)";
    ctx.fill();

    ctx.beginPath();
    ctx.arc(cx, cy, 7.5, 0, Math.PI * 2);
    ctx.fillStyle = "#9E7316";
    ctx.fill();
    ctx.strokeStyle = "#0F172A";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = "#0F172A";
    ctx.font = "bold 12px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(
      isCandidateUnverified
        ? `CANDIDATE LOCATION — UNVERIFIED (${plat.toFixed(4)}, ${plon.toFixed(4)})`
        : `${title.slice(0, 26)} (${plat.toFixed(4)}, ${plon.toFixed(4)})`,
      cx,
      cy + 28
    );
  }, [coords, geospatial, hasPoint, isCandidateUnverified, pan, plat, plon, title, zoom]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
        <div>
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
            <Compass className="h-4 w-4" /> Section 06 · Geographical Screening Map
          </div>
          <div className="text-xs text-slate-600 mt-0.5">
            Dataset: <strong>{geospatial.dataset_name}</strong> ({geospatial.dataset_update_date}) ·{" "}
            Coordinates:{" "}
            <strong>
              {hasPoint ? `${plat.toFixed(5)}° N, ${plon.toFixed(5)}° E` : coords.validation_status}
            </strong>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setZoom((z) => Math.min(3.5, z * 1.2))}
            className="rounded-lg border border-slate-300 bg-slate-50 p-1.5 text-slate-700 hover:bg-slate-100"
            aria-label="Zoom in map"
          >
            <ZoomIn className="h-4 w-4" />
          </button>
          <button
            onClick={() => setZoom((z) => Math.max(0.6, z / 1.2))}
            className="rounded-lg border border-slate-300 bg-slate-50 p-1.5 text-slate-700 hover:bg-slate-100"
            aria-label="Zoom out map"
          >
            <ZoomOut className="h-4 w-4" />
          </button>
          <button
            onClick={() => {
              setZoom(1.0);
              setPan({ x: 0, y: 0 });
            }}
            className="rounded-lg border border-slate-300 bg-slate-50 p-1.5 text-slate-700 hover:bg-slate-100"
            aria-label="Center map"
          >
            <LocateFixed className="h-4 w-4" />
          </button>
        </div>
      </div>

      {coords.warning && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700 mt-0.5" />
          <span>{coords.warning}</span>
        </div>
      )}

      <div className="relative overflow-hidden rounded-lg border border-slate-200">
        <canvas
          ref={canvasRef}
          className="w-full block cursor-grab active:cursor-grabbing"
          onMouseDown={(e) => {
            dragRef.current = { down: true, x: e.clientX, y: e.clientY };
          }}
          onMouseUp={() => {
            dragRef.current.down = false;
          }}
          onMouseLeave={() => {
            dragRef.current.down = false;
          }}
          onMouseMove={(e) => {
            if (!dragRef.current.down) return;
            const dx = e.clientX - dragRef.current.x;
            const dy = e.clientY - dragRef.current.y;
            setPan((p) => ({ x: p.x + dx, y: p.y + dy }));
            dragRef.current.x = e.clientX;
            dragRef.current.y = e.clientY;
          }}
        />
      </div>

      <div className="flex items-start gap-2 rounded-lg bg-slate-50 border border-slate-200 p-2.5 text-[11.5px] text-slate-600">
        <Info className="h-4 w-4 shrink-0 text-slate-500 mt-0.5" />
        <span>
          <strong>Geospatial Limitation:</strong> {coords.boundary_disclaimer}{" "}
          {geospatial.screening_disclaimer}
        </span>
      </div>

      {/* Traceable 8-Column Geospatial Findings Table */}
      {geospatial.geospatial_findings.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          <table className="min-w-full text-left text-xs">
            <thead className="bg-slate-100 text-slate-800 border-b border-slate-200">
              <tr>
                <th className="px-3 py-2 font-semibold">Feature</th>
                <th className="px-3 py-2 font-semibold">Distance (m)</th>
                <th className="px-3 py-2 font-semibold">Dataset &amp; Date</th>
                <th className="px-3 py-2 font-semibold">Status</th>
                <th className="px-3 py-2 font-semibold">Risk Relevance</th>
                <th className="px-3 py-2 font-semibold">Required Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {geospatial.geospatial_findings.map((g, i) => (
                <tr key={i} className={g.within_screening_band ? "bg-red-50/40" : "bg-white"}>
                  <td className="px-3 py-2 font-medium text-slate-900">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3 w-3 text-amber-700" />
                      {g.feature_name}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-semibold">
                    {g.distance_meters !== null ? `${g.distance_meters} m` : "N/A"}
                  </td>
                  <td className="px-3 py-2 text-slate-600">
                    {g.source_dataset} ({g.dataset_update_date})
                  </td>
                  <td className="px-3 py-2 text-slate-700">{g.verification_status}</td>
                  <td className="px-3 py-2 font-semibold">
                    <span className={g.within_screening_band ? "text-red-700" : "text-emerald-700"}>
                      {g.risk_relevance}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-slate-600">{g.required_next_action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

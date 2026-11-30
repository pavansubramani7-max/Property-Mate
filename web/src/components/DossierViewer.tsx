"use client";

import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileText, MapPin, Printer, Search, ShieldAlert } from "lucide-react";
import type { InvestigationRecord } from "@/lib/types";
import { downloadInvestigationExport } from "@/lib/api";
import PropertyGeoMap from "./PropertyGeoMap";

export default function DossierViewer({
  investigation,
  onClose,
}: {
  investigation: InvestigationRecord;
  onClose?: () => void;
}) {
  const dossier = investigation.dossier;
  const [selectedSection, setSelectedSection] = useState<number>(1);
  const [query, setQuery] = useState("");
  const [exportErr, setExportErr] = useState("");

  const sections = useMemo(() => {
    const all = dossier?.sections_10 || dossier?.sections || [];
    const ql = query.trim().toLowerCase();
    if (!ql) return all;
    return all.filter(
      (s) =>
        s.title.toLowerCase().includes(ql) ||
        s.summary.toLowerCase().includes(ql) ||
        s.key_points.some((k) => k.toLowerCase().includes(ql))
    );
  }, [dossier, query]);

  if (!dossier) return null;
  const suit = dossier.suitability;
  const rec = suit?.recommendation || "INSUFFICIENT EVIDENCE";
  const recBadge =
    rec === "PROCEED"
      ? "border-emerald-300 bg-emerald-50 text-emerald-900"
      : rec === "DO NOT PROCEED"
      ? "border-red-300 bg-red-50 text-red-900"
      : "border-amber-300 bg-amber-50 text-amber-900";

  const activeSec =
    sections.find((s) => s.section_number === selectedSection) || sections[0] || null;

  async function handleExport(fmt: "pdf" | "xlsx" | "html" | "json" | "csv") {
    setExportErr("");
    try {
      await downloadInvestigationExport(investigation.investigation_id, fmt);
    } catch (e) {
      setExportErr(e instanceof Error ? e.message : "Export failed");
    }
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm space-y-6">
      {/* Header & Exports */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-amber-800">
            <FileText className="h-4 w-4" />
            10-Section Property Intelligence Report · {dossier.investigation_id}
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900 serif-heading">
            {investigation.title}
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Property Classification: <strong>{dossier.property_classification}</strong> · Regime:{" "}
            <strong>{dossier.state_regime}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 no-print">
          {(["pdf", "xlsx", "html", "json", "csv"] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => handleExport(fmt)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold uppercase text-slate-800 hover:border-amber-600 hover:bg-amber-50 transition"
            >
              <Download className="h-3.5 w-3.5 text-amber-700" />
              {fmt}
            </button>
          ))}
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Printer className="h-3.5 w-3.5" /> Print
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
            >
              Close
            </button>
          )}
        </div>
      </div>

      {exportErr && (
        <div className="rounded-lg border border-red-300 bg-red-50 px-3 py-2 text-xs text-red-800">
          {exportErr}
        </div>
      )}

      {/* Executive Purchase Suitability Banner */}
      {suit && (
        <div className={`rounded-xl border p-4 grid gap-4 md:grid-cols-[1.5fr_1fr] items-center ${recBadge}`}>
          <div>
            <div className="text-[11px] font-bold uppercase tracking-widest opacity-80">
              Purchase Suitability Decision Intelligence
            </div>
            <div className="mt-1 text-xl font-bold serif-heading">
              {suit.recommendation} · {suit.suitability_score}/100
            </div>
            <p className="mt-1 text-xs leading-relaxed opacity-90">
              {suit.score_calculation_explanation}
            </p>
            <div className="mt-2 flex flex-wrap gap-3 text-[11px] font-semibold">
              <span>Evidence Coverage: {suit.evidence_coverage_pct}%</span>
              <span>Critical Overrides: {suit.critical_alerts_count}</span>
              <span>Missing Docs: {suit.missing_document_count}</span>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white/90 p-3 space-y-1.5 text-[11px] text-slate-800">
            <div className="font-bold uppercase tracking-wider text-slate-700 mb-1">
              7-Pillar Weighted Score Breakdown (Total 100)
            </div>
            {Object.entries(suit.pillar_scores).map(([pillar, val]) => {
              const max = suit.weights[pillar] || 20;
              return (
                <div key={pillar} className="space-y-0.5">
                  <div className="flex justify-between">
                    <span>{pillar}</span>
                    <strong>
                      {val}/{max}
                    </strong>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-amber-700"
                      style={{ width: `${Math.min(100, Math.round((val / max) * 100))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Honest Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700 mt-0.5" />
        <div>
          <strong>Documentary Outcome:</strong> {dossier.dossier_outcome}{" "}
          <span className="text-slate-500">
            (This report analyzes submitted evidence and reference GIS screening; it is not a government title certificate or substitute for a qualified property advocate.)
          </span>
        </div>
      </div>

      {/* Left-Side Compact 10-Section Navigation + Main Content */}
      <div className="grid gap-5 lg:grid-cols-[290px_1fr]">
        <aside className="space-y-3 no-print">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter 10 report sections..."
              className="w-full rounded-lg border border-slate-300 bg-white pl-8 pr-3 py-1.5 text-xs text-slate-900 focus:border-amber-600 focus:outline-none"
            />
          </div>

          <nav className="space-y-1">
            {sections.map((sec) => {
              const isSelected = activeSec?.section_number === sec.section_number;
              const hasWarn = sec.warnings.length > 0;
              return (
                <button
                  key={sec.code}
                  onClick={() => setSelectedSection(sec.section_number)}
                  className={`w-full text-left rounded-lg px-3 py-2 text-xs transition border ${
                    isSelected
                      ? "border-amber-600 bg-amber-50 text-slate-950 font-bold"
                      : "border-slate-200 bg-slate-50/70 text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-amber-800">
                      {sec.code}
                    </span>
                    {hasWarn ? (
                      <AlertTriangle className="h-3.5 w-3.5 text-red-600 shrink-0" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 shrink-0" />
                    )}
                  </div>
                  <div className="mt-0.5 line-clamp-2">
                    {sec.title.replace(/^SECTION\s+\d+\s+—\s+/i, "")}
                  </div>
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Active Section Body */}
        <main className="space-y-5 min-w-0">
          {activeSec && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-5 space-y-4">
              <div className="border-b border-slate-200 pb-3">
                <h3 className="text-lg font-bold text-slate-900 serif-heading">
                  {activeSec.title}
                </h3>
                <p className="mt-2 text-sm text-slate-700 leading-relaxed">{activeSec.summary}</p>
              </div>

              {activeSec.warnings.length > 0 && (
                <div className="space-y-1.5">
                  {activeSec.warnings.map((w, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-900"
                    >
                      <AlertTriangle className="h-4 w-4 shrink-0 text-red-700 mt-0.5" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>
              )}

              {activeSec.key_points.length > 0 && (
                <ul className="list-disc pl-5 space-y-1.5 text-xs text-slate-700">
                  {activeSec.key_points.map((kp, i) => (
                    <li key={i}>{kp}</li>
                  ))}
                </ul>
              )}

              {/* Embedded Interactive Geographical Property Map in Section 06 */}
              {activeSec.section_number === 6 && dossier.geospatial && (
                <PropertyGeoMap geospatial={dossier.geospatial} title={investigation.title} />
              )}

              {activeSec.table_rows.length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
                  <table className="min-w-full text-left text-xs">
                    <thead className="bg-slate-100 text-slate-800 border-b border-slate-200">
                      <tr>
                        {Object.keys(activeSec.table_rows[0]).map((col) => (
                          <th key={col} className="px-3 py-2 font-semibold">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {activeSec.table_rows.slice(0, 30).map((row, rIdx) => (
                        <tr key={rIdx} className="hover:bg-slate-50">
                          {Object.values(row).map((val, cIdx) => (
                            <td key={cIdx} className="px-3 py-2 text-slate-700">
                              {String(val ?? "-")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Always-Accessible Geospatial Quick Bar & Source Citations below */}
          {activeSec?.section_number !== 6 && dossier.geospatial && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex items-center gap-2 text-slate-700">
                <MapPin className="h-4 w-4 text-amber-700" />
                <span>
                  <strong>Property Coordinates:</strong>{" "}
                  {dossier.geospatial.coordinates.found
                    ? `${dossier.geospatial.coordinates.lat}, ${dossier.geospatial.coordinates.lon} (${dossier.geospatial.coordinates.validation_status})`
                    : dossier.geospatial.coordinates.validation_status}
                </span>
              </div>
              <button
                onClick={() => setSelectedSection(6)}
                className="font-semibold text-amber-800 hover:underline"
              >
                Inspect Section 06 Map &amp; Distances →
              </button>
            </div>
          )}

          {dossier.evidence_records.length > 0 && (
            <details className="rounded-xl border border-slate-200 bg-white p-4 text-xs">
              <summary className="cursor-pointer font-bold text-slate-900">
                Source-Linked Evidence Citations ({dossier.evidence_records.length})
              </summary>
              <div className="mt-3 grid gap-2.5 md:grid-cols-2">
                {dossier.evidence_records.slice(0, 10).map((ev, i) => (
                  <div key={i} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                    <div className="flex justify-between font-bold text-amber-800">
                      <span>{String(ev.evidence_id)}</span>
                      <span>
                        {String(ev.source_document)} · p.{String(ev.page_number)}
                      </span>
                    </div>
                    <p className="mt-1 font-mono text-[11px] text-slate-700">
                      {String(ev.exact_passage)}
                    </p>
                  </div>
                ))}
              </div>
            </details>
          )}
        </main>
      </div>
    </div>
  );
}

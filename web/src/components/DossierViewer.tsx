"use client";

import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileText, MapPin, Printer, Search, ShieldAlert } from "lucide-react";
import type { InvestigationRecord } from "@/lib/types";
import { downloadInvestigationExport } from "@/lib/api";
import PropertyGeoMap from "./PropertyGeoMap";

function formatColLabel(raw: string): string {
  const custom: Record<string, string> = {
    feature_name: "Feature Name",
    distance_meters: "Distance (m)",
    source_dataset: "Source Dataset",
    dataset_update_date: "Dataset Date",
    verification_status: "Verification Status",
    risk_relevance: "Risk Relevance",
    applicable_regulation_if_verified: "Applicable Regulation",
    required_next_action: "Required Next Action",
    risk_id: "Risk ID",
    risk_category: "Risk Category",
    severity: "Severity",
    confidence: "AI Confidence",
    evidence_summary: "Evidence Summary",
    explanation: "Detailed Explanation",
    potential_impact: "Potential Impact",
    recommended_action: "Recommended Action",
    responsible_authority: "Authority",
    resolution_status: "Status",
    event_id: "Event ID",
    sort_key: "Date Key",
    previous_party: "Previous Owner",
    new_party: "Purchaser / Claimant",
    transaction_type: "Transaction Type",
    execution_date: "Execution Date",
    registration_date: "Registration Date",
    document_number: "Doc / Reg No.",
    property_extent: "Property Extent",
    consideration: "Consideration",
    supporting_document: "Supporting Document",
    page_number: "Page",
    notes: "Notes",
  };
  if (custom[raw]) return custom[raw];
  return raw
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function renderBoldText(text: string): React.ReactNode {
  const cleaned = text.replace(/`([^`]+)`/g, "$1");
  const parts = cleaned.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-bold text-black">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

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
      ? "border-emerald-500 bg-emerald-50 text-black"
      : rec === "DO NOT PROCEED"
      ? "border-red-500 bg-red-50 text-black"
      : "border-amber-500 bg-amber-50 text-black";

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
    <div className="rounded-2xl border-2 border-slate-300 bg-white p-5 sm:p-6 shadow-sm space-y-6 report-sheet text-black">
      {/* Header & Exports */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-slate-300 pb-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-amber-900">
            <FileText className="h-4 w-4" />
            10-Section Property Intelligence Report · {dossier.investigation_id}
          </div>
          <h2 className="mt-1 text-2xl font-bold text-black serif-heading">
            {investigation.title}
          </h2>
          <p className="mt-1 text-sm font-semibold text-black">
            Property Classification: <strong className="font-bold">{dossier.property_classification}</strong> · Regime:{" "}
            <strong className="font-bold">{dossier.state_regime}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 no-print">
          {(["pdf", "xlsx", "html", "json", "csv"] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => handleExport(fmt)}
              className="inline-flex items-center gap-1.5 rounded-lg border-2 border-slate-400 bg-slate-100 px-3 py-1.5 text-xs font-bold uppercase text-black hover:border-amber-700 hover:bg-amber-50 transition"
            >
              <Download className="h-3.5 w-3.5 text-amber-800" />
              {fmt}
            </button>
          ))}
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg border-2 border-slate-400 bg-white px-3 py-1.5 text-xs font-bold text-black hover:bg-slate-100"
          >
            <Printer className="h-3.5 w-3.5" /> Print
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-slate-100 px-3 py-1.5 text-xs font-bold text-black hover:bg-slate-200"
            >
              Close
            </button>
          )}
        </div>
      </div>

      {exportErr && (
        <div className="rounded-lg border-2 border-red-500 bg-red-50 px-3 py-2 text-sm font-bold text-red-900">
          {exportErr}
        </div>
      )}

      {/* Executive Purchase Suitability Banner */}
      {suit && (
        <div className={`rounded-xl border-2 p-5 grid gap-5 md:grid-cols-[1.5fr_1fr] items-center ${recBadge}`}>
          <div>
            <div className="text-xs font-bold uppercase tracking-widest text-black">
              Purchase Suitability Decision Intelligence
            </div>
            <div className="mt-1 text-2xl font-bold text-black serif-heading">
              {suit.recommendation} · {suit.suitability_score}/100
            </div>
            <p className="mt-2 text-sm font-semibold leading-relaxed text-black">
              {suit.score_calculation_explanation}
            </p>
            <div className="mt-3 flex flex-wrap gap-4 text-xs font-bold text-black">
              <span>Evidence Coverage: {suit.evidence_coverage_pct}%</span>
              <span>Critical Blockers: {suit.critical_alerts_count}</span>
              <span>Missing Documents: {suit.missing_document_count}</span>
            </div>
          </div>

          <div className="rounded-lg border-2 border-slate-400 bg-white p-3.5 space-y-2 text-xs font-semibold text-black">
            <div className="font-bold uppercase tracking-wider text-black mb-1 border-b border-slate-300 pb-1">
              7-Pillar Weighted Score Breakdown (Total 100)
            </div>
            {Object.entries(suit.pillar_scores).map(([pillar, val]) => {
              const max = suit.weights[pillar] || 20;
              return (
                <div key={pillar} className="space-y-0.5">
                  <div className="flex justify-between text-black">
                    <span className="font-bold">{pillar}</span>
                    <strong className="font-bold">
                      {val}/{max}
                    </strong>
                  </div>
                  <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden border border-slate-300">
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
      <div className="flex items-start gap-2.5 rounded-xl border-2 border-slate-300 bg-slate-50 p-3.5 text-sm font-semibold text-black">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-800 mt-1" />
        <div>
          <strong className="font-bold">Documentary Outcome:</strong> {dossier.dossier_outcome}{" "}
          <span className="font-medium text-black">
            (Analyzes submitted evidence and reference GIS screening; not a government title certificate or substitute for a qualified property advocate.)
          </span>
        </div>
      </div>

      {/* Left-Side Compact 10-Section Navigation + Main Content */}
      <div className="grid gap-5 lg:grid-cols-[295px_1fr]">
        <aside className="space-y-3 no-print">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-700" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter 10 report sections..."
              className="w-full rounded-lg border-2 border-slate-400 bg-white pl-8 pr-3 py-1.5 text-sm font-semibold text-black focus:border-amber-700 focus:outline-none"
            />
          </div>

          <nav className="space-y-1.5">
            {sections.map((sec) => {
              const isSelected = activeSec?.section_number === sec.section_number;
              const hasWarn = sec.warnings.length > 0;
              return (
                <button
                  key={sec.code}
                  onClick={() => setSelectedSection(sec.section_number)}
                  className={`w-full text-left rounded-lg px-3 py-2.5 text-xs transition border-2 ${
                    isSelected
                      ? "border-amber-700 bg-amber-50 text-black font-bold shadow-sm"
                      : "border-slate-300 bg-slate-50 text-black font-semibold hover:bg-slate-100"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-amber-900">
                      {sec.code}
                    </span>
                    {hasWarn ? (
                      <AlertTriangle className="h-3.5 w-3.5 text-red-700 shrink-0" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700 shrink-0" />
                    )}
                  </div>
                  <div className="mt-0.5 line-clamp-2 text-[13px] font-bold text-black">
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
            <div className="rounded-xl border-2 border-slate-300 bg-white p-5 space-y-4">
              <div className="border-b-2 border-slate-300 pb-3">
                <h3 className="text-xl font-bold text-black serif-heading">
                  {activeSec.title}
                </h3>
                <p className="mt-2 text-[15px] font-medium text-black leading-relaxed">
                  {renderBoldText(activeSec.summary)}
                </p>
              </div>

              {activeSec.warnings.length > 0 && (
                <div className="space-y-2">
                  {activeSec.warnings.map((w, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2 rounded-lg border-2 border-red-400 bg-red-50 px-3.5 py-2.5 text-sm font-bold text-red-950"
                    >
                      <AlertTriangle className="h-4 w-4 shrink-0 text-red-800 mt-0.5" />
                      <span>{renderBoldText(w)}</span>
                    </div>
                  ))}
                </div>
              )}

              {activeSec.key_points.length > 0 && (
                <ul className="list-disc pl-5 space-y-1.5 text-[14px] font-semibold text-black">
                  {activeSec.key_points.map((kp, i) => (
                    <li key={i}>{renderBoldText(kp)}</li>
                  ))}
                </ul>
              )}

              {/* Embedded Interactive Geographical Property Map in Section 06 */}
              {activeSec.section_number === 6 && dossier.geospatial && (
                <PropertyGeoMap geospatial={dossier.geospatial} title={investigation.title} />
              )}

              {activeSec.table_rows.length > 0 && (
                <div>
                  <div className="mb-1.5 flex items-center justify-between text-xs font-bold text-black">
                    <span>
                      Structured Register Sheet ({activeSec.table_rows.length} row{activeSec.table_rows.length === 1 ? "" : "s"} · Scroll horizontally &amp; vertically)
                    </span>
                    <button
                      onClick={() => handleExport("xlsx")}
                      className="text-amber-900 underline font-bold hover:text-black"
                    >
                      Download Full 9-Sheet Excel (.xlsx)
                    </button>
                  </div>
                  <div className="sheet-scroll-box">
                    <table className="text-left text-[13.5px]">
                      <thead>
                        <tr>
                          {Object.keys(activeSec.table_rows[0]).map((col) => (
                            <th key={col} className="px-3.5 py-2.5 min-w-[145px] whitespace-nowrap">
                              {formatColLabel(col)}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {activeSec.table_rows.slice(0, 60).map((row, rIdx) => (
                          <tr key={rIdx} className={rIdx % 2 === 0 ? "bg-white hover:bg-amber-50/40" : "bg-slate-50 hover:bg-amber-50/40"}>
                            {Object.values(row).map((val, cIdx) => {
                              const rawTxt = String(val ?? "-");
                              const badgeCls =
                                rawTxt === "CRITICAL"
                                  ? "inline-block rounded bg-red-100 border border-red-500 px-2 py-0.5 text-red-950 font-bold"
                                  : rawTxt === "HIGH" || rawTxt === "MODERATE"
                                  ? "inline-block rounded bg-amber-100 border border-amber-500 px-2 py-0.5 text-black font-bold"
                                  : "";
                              return (
                                <td key={cIdx} className="px-3.5 py-2.5 min-w-[145px] max-w-[360px] whitespace-normal break-words">
                                  {badgeCls ? <span className={badgeCls}>{rawTxt}</span> : rawTxt}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Always-Accessible Geospatial Quick Bar & Source Citations below */}
          {activeSec?.section_number !== 6 && dossier.geospatial && (
            <div className="rounded-xl border-2 border-slate-300 bg-slate-50 p-4 flex flex-wrap items-center justify-between gap-3 text-sm font-semibold text-black">
              <div className="flex items-center gap-2 text-black">
                <MapPin className="h-4 w-4 text-amber-800" />
                <span>
                  <strong className="font-bold">Property Coordinates:</strong>{" "}
                  {dossier.geospatial.coordinates.found
                    ? `${dossier.geospatial.coordinates.lat}, ${dossier.geospatial.coordinates.lon} (${dossier.geospatial.coordinates.validation_status})`
                    : dossier.geospatial.coordinates.validation_status}
                </span>
              </div>
              <button
                onClick={() => setSelectedSection(6)}
                className="font-bold text-amber-900 hover:underline"
              >
                Inspect Section 06 Map &amp; Distances →
              </button>
            </div>
          )}

          {dossier.evidence_records.length > 0 && (
            <details className="rounded-xl border-2 border-slate-300 bg-white p-4 text-sm text-black">
              <summary className="cursor-pointer font-bold text-black">
                Source-Linked Evidence Citations ({dossier.evidence_records.length})
              </summary>
              <div className="mt-3 grid gap-2.5 md:grid-cols-2">
                {dossier.evidence_records.slice(0, 12).map((ev, i) => (
                  <div key={i} className="rounded-lg border border-slate-400 bg-slate-50 p-3">
                    <div className="flex justify-between font-bold text-amber-900">
                      <span>{String(ev.evidence_id)}</span>
                      <span>
                        {String(ev.source_document)} · p.{String(ev.page_number)}
                      </span>
                    </div>
                    <p className="mt-1 text-xs font-semibold text-black">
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

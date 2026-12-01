"use client";

import React, { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileText, Printer, Search, ShieldAlert } from "lucide-react";
import type { InvestigationRecord } from "@/lib/types";
import { downloadInvestigationExport } from "@/lib/api";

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
  const [showInfoRisks, setShowInfoRisks] = useState(false);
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

  const ex = dossier.executive_summary;
  const sec1Rows = (sections.find((s) => s.section_number === 1)?.table_rows || []) as Array<Record<string, unknown>>;
  const sec1Field = (needle: string): string => {
    const hit = sec1Rows.find((r) => String(r["Key Field"] || "").toLowerCase().includes(needle.toLowerCase()));
    return hit ? String(hit["Value"] || "") : "";
  };
  const buyerSnap = ex?.current_buyer || ex?.owners_buyers || sec1Field("Buyers") || "Not stated in supplied records";
  const sellerSnap = ex?.current_seller || ex?.sellers_previous || sec1Field("Sellers") || "Not stated in supplied records";
  const surveySnap = ex?.property_identity || sec1Field("Survey") || "Not stated";
  const extentSnap = ex?.property_extent || "Not stated";
  const valueSnap = ex?.consideration_amount || sec1Field("Consideration") || "Not stated";

  const sc = dossier.statutory_costs;
  const tl = dossier.timeline_forensics;

  return (
    <div className="rounded-2xl border border-[#C9E0DC] bg-white p-6 sm:p-8 shadow-sm space-y-6 report-sheet text-[#16302E]">
      {/* Clean Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#C9E0DC] pb-4">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-[#B8DBD6] bg-[#E2F1EF] px-3 py-1 text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">
            <FileText className="h-4 w-4" />
            10-Section Property Intelligence Report · {dossier.investigation_id}
          </div>
          <h2 className="mt-2 text-2xl font-semibold text-[#0F5B57] serif-heading">
            {investigation.title}
          </h2>
          <p className="mt-1.5 text-base font-normal text-[#415B58]">
            Property Classification: <strong className="font-semibold text-[#16302E]">{dossier.property_classification}</strong> · Regime:{" "}
            <strong className="font-semibold text-[#16302E]">{dossier.state_regime}</strong>
          </p>
        </div>

        <div className="flex items-center gap-2 no-print">
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C9E0DC] bg-white px-3.5 py-2 text-xs font-semibold text-[#0F5B57] hover:bg-[#F6FAF9]"
          >
            <Printer className="h-3.5 w-3.5" /> Print
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="rounded-xl border border-[#C9E0DC] bg-[#E2F1EF] px-3.5 py-2 text-xs font-semibold text-[#0F5B57] hover:bg-[#D1EAE5]"
            >
              Close
            </button>
          )}
        </div>
      </div>

      {exportErr && (
        <div className="rounded-xl border border-red-400 bg-red-50 px-4 py-3 text-base font-medium text-red-900">
          {exportErr}
        </div>
      )}

      {/* Title Verification Status & Closing Clearance Banner */}
      {suit && (
        <div className={`rounded-2xl border p-6 grid gap-5 md:grid-cols-[1.5fr_1fr] items-center shadow-sm ${recBadge}`}>
          <div>
            <div className="text-xs font-semibold uppercase tracking-widest text-[#415B58]">
              Title &amp; Documentary Verification Status
            </div>
            <div className="mt-1 text-2xl font-semibold text-[#16302E] serif-heading">
              {suit.recommendation}
            </div>
            <p className="mt-2 text-base font-normal leading-relaxed text-[#16302E]">
              {suit.score_calculation_explanation}
            </p>
            <div className="mt-4 flex flex-wrap gap-2.5 text-sm font-medium text-[#0F5B57]">
              <span className="rounded-full bg-[#E2F1EF] border border-[#B8DBD6] px-3 py-1">Blockers: {suit.critical_alerts_count}</span>
              <span className="rounded-full bg-[#E2F1EF] border border-[#B8DBD6] px-3 py-1">Errors Flagged: {dossier.all_findings?.length || 0}</span>
              <span className="rounded-full bg-[#E2F1EF] border border-[#B8DBD6] px-3 py-1">Pending Docs: {suit.missing_document_count}</span>
              {tl?.span_summary && (
                <span className="rounded-full bg-[#E2F1EF] border border-[#B8DBD6] px-3 py-1">{tl.span_summary}</span>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#C9E0DC] bg-white p-4 space-y-2 text-sm font-normal text-[#16302E] shadow-sm">
            <div className="font-semibold uppercase tracking-wider text-[#0F5B57] mb-1 border-b border-[#E2F1EF] pb-1.5">
              Pre-Closing Priority Actions
            </div>
            {suit.critical_overrides.length > 0 ? (
              <ul className="list-disc pl-5 space-y-1.5 text-red-900 font-medium">
                {suit.critical_overrides.slice(0, 3).map((ov, i) => (
                  <li key={i}>{ov.reason}</li>
                ))}
              </ul>
            ) : (
              <ul className="list-disc pl-5 space-y-1.5 text-[#16302E] font-normal">
                {suit.conditions_before_token.slice(0, 2).map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {/* 4-Card High-Visibility Buyer / Seller / Property Snapshot Strip (Coastal Teal Mint Theme) */}
      <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-[#C9E0DC] border-t-4 border-t-[#0F5B57] bg-gradient-to-b from-[#E2F1EF]/70 to-white p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">Buyer / Purchaser</div>
          <div className="mt-1.5 text-lg font-semibold text-[#16302E] break-words">{buyerSnap}</div>
          <div className="mt-1 text-xs font-normal text-[#415B58]">Current transferee / owner on record</div>
        </div>
        <div className="rounded-xl border border-[#C9E0DC] border-t-4 border-t-[#0F766E] bg-gradient-to-b from-[#E2F1EF]/55 to-white p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">Seller / Vendor</div>
          <div className="mt-1.5 text-lg font-semibold text-[#16302E] break-words">{sellerSnap}</div>
          <div className="mt-1 text-xs font-normal text-[#415B58]">{ex?.sellers_previous && ex.sellers_previous !== sellerSnap ? ex.sellers_previous : "Transferor / predecessor chain"}</div>
        </div>
        <div className="rounded-xl border border-[#C9E0DC] border-t-4 border-t-[#0D9488] bg-gradient-to-b from-[#E2F1EF]/45 to-white p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">Survey &amp; Property ID</div>
          <div className="mt-1.5 text-lg font-semibold text-[#16302E] break-words">{surveySnap}</div>
          <div className="mt-1 text-xs font-normal text-[#415B58]">Extent: {extentSnap}</div>
        </div>
        <div className="rounded-xl border border-[#C9E0DC] border-t-4 border-t-[#14B8A6] bg-gradient-to-b from-[#E2F1EF]/35 to-white p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">Consideration &amp; Closing Govt</div>
          <div className="mt-1.5 text-lg font-semibold text-[#16302E] break-words">{valueSnap}</div>
          <div className="mt-1 text-xs font-normal text-[#415B58]">
            {sc && (sc.estimated_total_govt_outflow_inr || 0) > 0
              ? `Est. Stamp+Reg: Rs. ${Number(sc.estimated_total_govt_outflow_inr).toLocaleString()}${sc.tds_applicable ? " · 1% TDS" : ""}`
              : `${dossier.all_findings?.length || 0} Flag(s) · ${dossier.missing_records?.length || 0} Pending`}
          </div>
        </div>
      </div>

      {/* Honest Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border-2 border-slate-300 bg-slate-50 p-3.5 text-sm font-semibold text-black">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-800 mt-1" />
        <div>
          <strong className="font-bold">Documentary Outcome:</strong> {dossier.dossier_outcome}{" "}
          <span className="font-medium text-black">
            (Analyzes submitted evidence only; not a government title certificate or substitute for a qualified property advocate.)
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

          <nav className="space-y-2">
            {sections.map((sec) => {
              const isSelected = activeSec?.section_number === sec.section_number;
              const hasWarn = sec.warnings.length > 0;
              return (
                <button
                  key={sec.code}
                  onClick={() => setSelectedSection(sec.section_number)}
                  className={`w-full text-left rounded-xl px-3.5 py-3 text-sm transition border ${
                    isSelected
                      ? "border-[#0F5B57] bg-[#E2F1EF] text-[#0F5B57] font-semibold shadow-sm"
                      : "border-[#C9E0DC] bg-[#F6FAF9] text-[#16302E] font-medium hover:border-[#0F766E] hover:bg-white"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-[#0F5B57]">
                      {sec.code}
                    </span>
                    {hasWarn ? (
                      <AlertTriangle className="h-4 w-4 text-red-600 shrink-0" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 text-[#0F766E] shrink-0" />
                    )}
                  </div>
                  <div className="mt-1 line-clamp-2 text-[15px] font-semibold text-[#16302E]">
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
            <div className="rounded-2xl border border-[#C9E0DC] bg-white p-6 space-y-5 shadow-sm">
              <div className="border-b border-[#E2F1EF] pb-4">
                <span className="inline-block rounded-full border border-[#B8DBD6] bg-[#E2F1EF] px-3 py-0.5 text-xs font-semibold uppercase tracking-wider text-[#0F5B57] mb-2">
                  {activeSec.code}
                </span>
                <h3 className="text-xl font-semibold text-[#0F5B57] serif-heading">
                  {activeSec.title.replace(/^SECTION\s+\d+\s+—\s+/i, "")}
                </h3>
                <div className="mt-3 rounded-xl border-l-4 border-l-[#0F5B57] bg-[#F6FAF9] p-4 text-base font-normal text-[#16302E] leading-relaxed">
                  {renderBoldText(activeSec.summary)}
                </div>
              </div>

              {activeSec.section_number === 3 && tl?.chain_svg && (
                <div className="overflow-x-auto" dangerouslySetInnerHTML={{ __html: tl.chain_svg }} />
              )}

              {activeSec.section_number === 6 && tl?.milestones && tl.milestones.length > 0 && (
                <div className="space-y-2.5 border-l-2 border-[#B8DBD6] pl-4">
                  {tl.milestones.slice(0, 8).map((m) => (
                    <div key={m.step} className="rounded-xl border border-[#C9E0DC] bg-[#F6FAF9] px-4 py-3 text-sm">
                      <div className="flex flex-wrap justify-between gap-2 mb-1">
                        <span className="rounded-full bg-[#E2F1EF] px-2.5 py-0.5 text-xs font-semibold text-[#0F5B57]">{m.date}</span>
                        <span className="text-xs font-medium text-[#415B58]">{m.gap_label} · {m.document} (p.{m.page})</span>
                      </div>
                      <div className="font-semibold text-[#16302E]">{m.event_type}</div>
                      <div className="text-xs text-[#415B58] mt-0.5">Parties: {m.parties}</div>
                    </div>
                  ))}
                </div>
              )}

              {activeSec.warnings.length > 0 && (
                <div className="space-y-2.5">
                  {activeSec.warnings.map((w, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2.5 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-base font-medium text-red-950"
                    >
                      <AlertTriangle className="h-5 w-5 shrink-0 text-red-700 mt-0.5" />
                      <span>{renderBoldText(w)}</span>
                    </div>
                  ))}
                </div>
              )}

              {activeSec.key_points.length > 0 && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeSec.key_points.map((kp, i) => (
                    <div key={i} className="rounded-xl border border-[#C9E0DC] bg-[#F6FAF9] px-4 py-3 text-[15.5px] font-normal text-[#16302E] leading-relaxed">
                      {renderBoldText(kp)}
                    </div>
                  ))}
                </div>
              )}

              {/* Full-Document Errors, Contradictions & Risk Flags Panel */}
              {(activeSec.section_number === 1 || activeSec.section_number === 2 || activeSec.section_number === 9) &&
                (dossier.all_findings?.length || 0) > 0 && (
                <div className="rounded-xl border-2 border-red-400 bg-red-50/40 p-4 space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-red-900">
                      Detected Document Errors, Contradictions &amp; Review Flags ({dossier.all_findings?.length || 0})
                    </span>
                  </div>
                  <div className="sheet-scroll-box">
                    <table className="min-w-full text-left text-xs">
                      <thead>
                        <tr>
                          <th className="px-3 py-2 font-bold text-black">Document</th>
                          <th className="px-3 py-2 font-bold text-black">Page</th>
                          <th className="px-3 py-2 font-bold text-black">Category</th>
                          <th className="px-3 py-2 font-bold text-black">Severity</th>
                          <th className="px-3 py-2 font-bold text-black">Extracted</th>
                          <th className="px-3 py-2 font-bold text-black">Explanation</th>
                        </tr>
                      </thead>
                      <tbody>
                        {dossier.all_findings!.map((errItem, eIdx) => {
                          const sevRaw = String(errItem.Severity || errItem.Classification || "review").toUpperCase();
                          const isHigh = sevRaw.includes("ERROR") || sevRaw.includes("CRITICAL");
                          return (
                            <tr key={errItem["Finding ID"] || eIdx}>
                              <td className="px-3 py-2 font-bold text-black">{errItem.Document}</td>
                              <td className="px-3 py-2 font-semibold text-black">{String(errItem.Page)}</td>
                              <td className="px-3 py-2 font-semibold text-black">{errItem.Field}</td>
                              <td className="px-3 py-2">
                                <span
                                  className={`inline-block rounded border px-2 py-0.5 text-[11px] font-bold ${
                                    isHigh
                                      ? "border-red-700 bg-red-100 text-red-950"
                                      : "border-amber-700 bg-amber-100 text-black"
                                  }`}
                                >
                                  {errItem.Classification || sevRaw}
                                </span>
                              </td>
                              <td className="px-3 py-2 font-mono text-black">{errItem.Extracted}</td>
                              <td className="px-3 py-2 font-medium text-black">{errItem.Explanation}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {activeSec.section_number === 9 && (
                <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                  <span>
                    Showing{" "}
                    {showInfoRisks
                      ? "all 12 risk categories"
                      : "actionable risks (hiding unassessed Informational filler)"}
                  </span>
                  <button
                    onClick={() => setShowInfoRisks((v) => !v)}
                    className="rounded border border-slate-300 bg-slate-50 px-2.5 py-1 font-bold text-black hover:bg-slate-100"
                  >
                    {showInfoRisks ? "Hide Informational" : "Show All 12"}
                  </button>
                </div>
              )}

              {activeSec.table_rows.length > 0 && (() => {
                const visibleRows =
                  activeSec.section_number === 9 && !showInfoRisks
                    ? activeSec.table_rows.filter(
                        (r) => String(r.severity || "").toUpperCase() !== "INFORMATIONAL"
                      )
                    : activeSec.table_rows;
                if (!visibleRows.length) {
                  return (
                    <div className="rounded-lg border border-emerald-300 bg-emerald-50 px-3.5 py-2.5 text-xs font-bold text-emerald-950">
                      Zero critical, high, or moderate risks flagged in Section 09.
                    </div>
                  );
                }
                return (
                <div>
                  <div className="mb-1.5 flex items-center justify-between text-xs font-bold text-black">
                    <span>
                      Structured Register Sheet ({visibleRows.length} row{visibleRows.length === 1 ? "" : "s"} · Scroll horizontally &amp; vertically)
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
                          {Object.keys(visibleRows[0]).map((col) => (
                            <th key={col} className="px-3.5 py-2.5 min-w-[145px] whitespace-nowrap">
                              {formatColLabel(col)}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {visibleRows.slice(0, 60).map((row, rIdx) => (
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
                );
              })()}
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

      {/* Bottom-Only Download Bar (Coastal Teal Mint Theme) */}
      <div className="rounded-2xl border border-[#C9E0DC] bg-[#F6FAF9] p-4 flex flex-wrap items-center justify-between gap-3 no-print">
        <div className="text-sm font-semibold text-[#0F5B57]">
          Download Complete 10-Section Report &amp; Evidence Bundle
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {(["pdf", "xlsx", "html", "json", "csv"] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => handleExport(fmt)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-4 py-2 text-xs font-semibold uppercase transition ${
                fmt === "pdf"
                  ? "border-[#0F5B57] bg-[#0F5B57] text-white hover:bg-[#0B4643] shadow-sm"
                  : "border-[#C9E0DC] bg-white text-[#16302E] hover:border-[#0F5B57] hover:bg-[#E2F1EF]"
              }`}
            >
              <Download className={`h-3.5 w-3.5 ${fmt === "pdf" ? "text-white" : "text-[#0F5B57]"}`} />
              {fmt}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { Download, FileText, Search, ShieldAlert } from "lucide-react";
import type { InvestigationRecord } from "@/lib/types";
import { downloadInvestigationExport } from "@/lib/api";
import { ChronologyTimeline, RiskHeatmapChart } from "./AnalyticsCharts";

const OwnershipGraph3D = dynamic(() => import("./OwnershipGraph3D"), { ssr: false });

export default function DossierViewer({
  investigation,
  onClose,
}: {
  investigation: InvestigationRecord;
  onClose?: () => void;
}) {
  const dossier = investigation.dossier;
  const [query, setQuery] = useState("");
  const [activeTab, setActiveTab] = useState<"sections" | "visuals" | "evidence">("sections");
  const [exportErr, setExportErr] = useState("");

  const sections = useMemo(() => {
    const all = dossier?.sections_27 || [];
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

  async function handleExport(fmt: "pdf" | "xlsx" | "html" | "json" | "csv") {
    setExportErr("");
    try {
      await downloadInvestigationExport(investigation.investigation_id, fmt);
    } catch (e) {
      setExportErr(e instanceof Error ? e.message : "Export failed");
    }
  }

  return (
    <div className="rounded-2xl border border-amber-500/30 bg-white dark:bg-navy-900/95 p-5 shadow-2xl space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 dark:border-amber-500/20 pb-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-amber-600 dark:text-amber-400">
            <FileText className="h-4 w-4" />
            27-Section Property Intelligence Dossier · {dossier.investigation_id}
          </div>
          <h3 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
            {investigation.title}
          </h3>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
            Classification: <strong>{dossier.property_classification}</strong> · Regime:{" "}
            <strong>{dossier.state_regime}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(["pdf", "xlsx", "html", "json", "csv"] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => handleExport(fmt)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-amber-500/30 px-3 py-1.5 text-xs font-bold uppercase text-slate-800 dark:text-amber-200 hover:bg-amber-500/10 transition"
            >
              <Download className="h-3.5 w-3.5" />
              {fmt}
            </button>
          ))}
          {onClose && (
            <button
              onClick={onClose}
              className="rounded-lg bg-slate-200 dark:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              Hide Dossier
            </button>
          )}
        </div>
      </div>

      {exportErr && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-600 dark:text-red-300">
          {exportErr}
        </div>
      )}

      <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-slate-900 dark:text-amber-100">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400 mt-0.5" />
        <div>
          <strong>INVESTIGATION OUTCOME:</strong> {dossier.dossier_outcome}{" "}
          <span className="opacity-80">
            (Documentary review summary only — not a legal title guarantee.)
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[
            { id: "sections", label: "All 27 Sections" },
            { id: "visuals", label: "3D Ownership, Risk & Timeline" },
            { id: "evidence", label: `Evidence & External Ledger (${dossier.evidence_records.length})` },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id as typeof activeTab)}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
                activeTab === t.id
                  ? "bg-amber-600 text-white"
                  : "border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {activeTab === "sections" && (
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-2.5 top-2 h-4 w-4 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search 27 sections..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 pl-8 pr-3 py-1.5 text-xs text-slate-900 dark:text-white"
            />
          </div>
        )}
      </div>

      {activeTab === "sections" && (
        <div className="space-y-3 max-h-[540px] overflow-y-auto pr-1">
          {sections.map((sec) => (
            <details
              key={sec.code}
              open={[1, 24, 25, 27].includes(sec.section_number)}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950/70 p-4"
            >
              <summary className="cursor-pointer font-bold text-sm text-slate-900 dark:text-amber-200">
                {sec.title}
              </summary>
              <div className="mt-3 space-y-2 text-xs legal-prose text-slate-700 dark:text-slate-200">
                <p>{sec.summary}</p>
                {sec.key_points.length > 0 && (
                  <ul className="list-disc pl-5 space-y-1">
                    {sec.key_points.map((kp, i) => (
                      <li key={i}>{kp}</li>
                    ))}
                  </ul>
                )}
                {sec.table_rows.length > 0 && (
                  <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800 mt-2">
                    <table className="min-w-full text-left text-[11px]">
                      <thead className="bg-slate-200/70 dark:bg-slate-800/80 text-slate-800 dark:text-amber-200">
                        <tr>
                          {Object.keys(sec.table_rows[0]).map((col) => (
                            <th key={col} className="px-2.5 py-1.5 font-semibold">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                        {sec.table_rows.slice(0, 15).map((row, rIdx) => (
                          <tr key={rIdx}>
                            {Object.values(row).map((val, cIdx) => (
                              <td key={cIdx} className="px-2.5 py-1.5">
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
            </details>
          ))}
        </div>
      )}

      {activeTab === "visuals" && (
        <div className="space-y-4">
          {investigation.graphs && (
            <OwnershipGraph3D
              nodes={investigation.graphs.nodes}
              edges={investigation.graphs.edges}
            />
          )}
          <RiskHeatmapChart items={dossier.twelve_risk_items} />
          <ChronologyTimeline events={dossier.events} />
        </div>
      )}

      {activeTab === "evidence" && (
        <div className="space-y-4 text-xs">
          <div className="grid gap-3 md:grid-cols-2">
            {dossier.evidence_records.slice(0, 12).map((ev, i) => (
              <div
                key={i}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950/70 p-3"
              >
                <div className="flex justify-between font-bold text-amber-700 dark:text-amber-300">
                  <span>{String(ev.evidence_id)}</span>
                  <span>
                    {String(ev.source_document)} · p.{String(ev.page_number)}
                  </span>
                </div>
                <p className="mt-1.5 font-mono text-[11px] text-slate-700 dark:text-slate-300">
                  {String(ev.exact_passage)}
                </p>
              </div>
            ))}
          </div>
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-3">
            <h4 className="font-bold text-slate-900 dark:text-amber-200 mb-2">
              External Verification Ledger (Honest Disclosure)
            </h4>
            <ul className="space-y-1.5 text-slate-600 dark:text-slate-300">
              {dossier.external_searches.map((es, idx) => (
                <li key={idx}>
                  <strong>{String(es.source_authority)}:</strong> {String(es.retrieval_status)} —{" "}
                  {String(es.search_result)}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}

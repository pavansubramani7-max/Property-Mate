"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ChronologyEvent, RiskItem } from "@/lib/types";

const SEV_SCORE: Record<string, { score: number; color: string }> = {
  CRITICAL: { score: 95, color: "#DC2626" },
  HIGH: { score: 75, color: "#EA580C" },
  MODERATE: { score: 52, color: "#D97706" },
  LOW: { score: 28, color: "#0284C7" },
  INFORMATIONAL: { score: 15, color: "#64748B" },
};

export function RiskHeatmapChart({ items }: { items: RiskItem[] }) {
  if (!items.length) return null;
  const data = items.map((r) => {
    const meta = SEV_SCORE[r.severity] || SEV_SCORE.INFORMATIONAL;
    return {
      name: (r.risk_category || r.category || "Risk").replace(" risk", ""),
      severity: r.severity,
      score: meta.score,
      confidence: Math.round((r.confidence || 0.8) * 100),
      color: meta.color,
      explanation: r.explanation,
    };
  });

  return (
    <div className="rounded-xl border border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900/75 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h4 className="text-sm font-bold text-slate-900 dark:text-amber-100">
          12-Category Property Evidence Risk Matrix
        </h4>
        <span className="text-xs text-slate-500 dark:text-slate-400">
          Severity separated from AI confidence
        </span>
      </div>
      <div className="h-[270px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ left: 20, right: 20, top: 4, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
            <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: "#94A3B8" }} />
            <YAxis dataKey="name" type="category" width={125} tick={{ fontSize: 11, fill: "#94A3B8" }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0B1120",
                borderColor: "rgba(212,175,55,0.4)",
                color: "#F8FAFC",
                fontSize: "12px",
              }}
              formatter={(_v, _k, item) => [
                `${item.payload.severity} (Conf: ${item.payload.confidence}%)`,
                "Assessment",
              ]}
            />
            <Bar dataKey="score" radius={[0, 6, 6, 0]}>
              {data.map((entry, idx) => (
                <Cell key={idx} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function FinancialChart({
  title,
  series,
}: {
  title: string;
  series: { label: string; value: number }[];
}) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900/75 p-4">
      <h4 className="mb-3 text-sm font-bold text-slate-900 dark:text-amber-100">{title}</h4>
      <div className="h-[200px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={series}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
            <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#94A3B8" }} />
            <YAxis tick={{ fontSize: 11, fill: "#94A3B8" }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0B1120",
                borderColor: "rgba(212,175,55,0.4)",
                color: "#F8FAFC",
              }}
            />
            <Bar dataKey="value" radius={[6, 6, 0, 0]}>
              {series.map((_, idx) => (
                <Cell key={idx} fill={idx === 0 ? "#D4AF37" : "#38BDF8"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function ChronologyTimeline({ events }: { events: ChronologyEvent[] }) {
  if (!events.length) return null;
  return (
    <div className="rounded-xl border border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900/75 p-4">
      <h4 className="mb-3 text-sm font-bold text-slate-900 dark:text-amber-100">
        Reconstructed Property & Transaction Timeline ({events.length} events)
      </h4>
      <div className="space-y-3 max-h-[320px] overflow-y-auto pr-1">
        {events.map((ev) => (
          <div
            key={ev.event_id}
            className="flex items-start gap-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950/70 p-3"
          >
            <div className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full bg-amber-500" />
            <div className="min-w-0 flex-1 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-bold text-amber-700 dark:text-amber-300">
                  {ev.event_date || "Date N/A"}
                </span>
                <span className="rounded bg-slate-200 dark:bg-slate-800 px-2 py-0.5 font-medium text-slate-800 dark:text-slate-200">
                  {ev.event_category}
                </span>
                <span className="text-slate-500 dark:text-slate-400">
                  {ev.source_document} · Page {ev.source_page}
                </span>
              </div>
              {ev.description && (
                <p className="mt-1 text-slate-700 dark:text-slate-300 leading-relaxed">
                  {ev.description}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

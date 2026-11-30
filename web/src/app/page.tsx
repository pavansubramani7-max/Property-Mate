"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  ExternalLink,
  FileSearch,
  Lock,
  MapPin,
  Moon,
  Send,
  ShieldCheck,
  Sparkles,
  Square,
  Sun,
  UploadCloud,
} from "lucide-react";
import type { AnswerMode, FeasibilityResult, LegitQueryResult } from "@/lib/types";
import { getCapabilities, streamPublicAsk } from "@/lib/api";
import { FinancialChart } from "@/components/AnalyticsCharts";
import PropertyMap from "@/components/PropertyMap";

const HeroScene3D = dynamic(() => import("@/components/HeroScene3D"), { ssr: false });

const DEMO_IDEAL_FEASIBILITY: FeasibilityResult = {
  buy_score: 96.2,
  verdict: "IDEAL / FEASIBLE TO PROCEED (SUBJECT TO ADVOCATE ORIGINAL VERIFICATION)",
  verdict_band: "IDEAL",
  ml_model_confidence: 0.94,
  sub_scores: {
    "Title & Legal Compliance": 98,
    "Lake & Waterbody Buffer Safety": 100,
    "Sewage / Stormwater Drain Safety": 100,
    "Encumbrance & Debt Clarity": 94,
    "Municipal / Govt Feasibility": 92,
  },
  coordinates: {
    found: true,
    lat: 12.9784,
    lon: 77.6408,
    provenance: "Extracted explicitly from Sale Deed (p.1)",
    source_document: "01_Indiranagar_Sale_Deed_Ideal.pdf",
    page_number: 1,
  },
  nearest_water_features: [
    { name: "Ulsoor Lake", kind: "lake", lat: 12.9817, lon: 77.6197, buffer_alert_m: 300, severity: "HIGH", distance_meters: 2317 },
    { name: "Shanti Nagar Drain", kind: "drain", lat: 12.9562, lon: 77.5978, buffer_alert_m: 300, severity: "CRITICAL", distance_meters: 5277 },
  ],
  alerts: [],
  lake_alert_active: false,
  drain_alert_active: false,
  govt_alert_active: false,
};

const DEMO_RISKY_FEASIBILITY: FeasibilityResult = {
  buy_score: 26.5,
  verdict: "NOT FEASIBLE — CRITICAL LEGAL / LAKE / DRAIN RISKS (DO NOT PROCEED)",
  verdict_band: "NOT_FEASIBLE",
  ml_model_confidence: 0.91,
  sub_scores: {
    "Title & Legal Compliance": 22,
    "Lake & Waterbody Buffer Safety": 12,
    "Sewage / Stormwater Drain Safety": 14,
    "Encumbrance & Debt Clarity": 35,
    "Municipal / Govt Feasibility": 18,
  },
  coordinates: {
    found: true,
    lat: 12.9279,
    lon: 77.6762,
    provenance: "Extracted explicitly from Deed & Notice (p.1)",
    source_document: "01_Bellandur_Yamalur_Deed_NonIdeal.pdf",
    page_number: 1,
  },
  nearest_water_features: [
    { name: "Yamalur Wetland Fringe", kind: "lake", lat: 12.9279, lon: 77.6762, buffer_alert_m: 500, severity: "CRITICAL", distance_meters: 0 },
    { name: "Bellandur Lake", kind: "lake", lat: 12.9352, lon: 77.668, buffer_alert_m: 450, severity: "CRITICAL", distance_meters: 1203 },
    { name: "KC Sewage Valley", kind: "drain", lat: 12.931, lon: 77.651, buffer_alert_m: 450, severity: "CRITICAL", distance_meters: 2750 },
  ],
  alerts: [
    {
      category: "LAKE_BUFFER_ALERT",
      severity: "CRITICAL",
      title: "Lake Buffer Alert: Within 0m of Yamalur Wetland Fringe",
      message: "Parcel coordinates sit directly inside NGT 30m-75m lake buffer & Bellandur flood catchment.",
      source_document: "01_Bellandur_Yamalur_Deed_NonIdeal.pdf",
      page_number: 1,
    },
    {
      category: "SEWAGE_DRAIN_TEXT_ALERT",
      severity: "CRITICAL",
      title: "Stormwater / Sewage Drain Buffer Risk",
      message: "Primary stormwater drain & open sewage drainage channel abuts the southern edge.",
      source_document: "02_Bellandur_BKhata_DrainNotice_NonIdeal.pdf",
      page_number: 1,
    },
    {
      category: "GOVT_REGULATORY_ALERT",
      severity: "CRITICAL",
      title: "Unconverted B-Khata & Demolition Notice",
      message: "B-Khata without DC conversion flagged with active civil suit O.S. No. 412/2024.",
      source_document: "03_Bellandur_Mortgage_Suit_EC_NonIdeal.pdf",
      page_number: 1,
    },
  ],
  lake_alert_active: true,
  drain_alert_active: true,
  govt_alert_active: true,
};

const EXAMPLE_PROMPTS = [
  "What is the difference between Sale Deed and Agreement of Sale under Section 54?",
  "Compare A-Khata vs B-Khata vs E-Khata in Karnataka property due diligence",
  "Calculate EMI for 65 lakhs at 8.5% for 20 years",
  "Explain how hybrid BM25 + TF-IDF + Knowledge Graph RAG improves legal precision",
];

const LANGUAGES = [
  "English",
  "ಕನ್ನಡ (Kannada)",
  "हिन्दी (Hindi)",
  "தமிழ் (Tamil)",
  "తెలుగు (Telugu)",
  "മലയാളം (Malayalam)",
];

const PUBLIC_MODES: AnswerMode[] = [
  "Combined Intelligence Mode",
  "Verified Research Mode",
  "General Intelligence Mode",
];

export default function LandingPage() {
  const [isLight, setIsLight] = useState(false);
  const [geoSample, setGeoSample] = useState<"ideal" | "risky">("risky");
  const [prompt, setPrompt] = useState("");
  const [mode, setMode] = useState<AnswerMode>("Combined Intelligence Mode");
  const [language, setLanguage] = useState("English");
  const [streaming, setStreaming] = useState(false);
  const [streamedText, setStreamedText] = useState("");
  const [result, setResult] = useState<LegitQueryResult | null>(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [providerDisclosure, setProviderDisclosure] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", !isLight);
  }, [isLight]);

  useEffect(() => {
    getCapabilities()
      .then((cap) => setProviderDisclosure(cap.provider_status.disclosure))
      .catch(() => {});
  }, []);

  async function handleAsk(textToSend?: string) {
    const q = (textToSend ?? prompt).trim();
    if (!q) return;
    setPrompt(q);
    setErrorMsg("");
    setResult(null);
    setStreamedText("");
    setStreaming(true);

    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      const payload = await streamPublicAsk(
        q,
        mode,
        language,
        (delta) => setStreamedText((prev) => prev + delta),
        ctrl.signal
      );
      setResult(payload);
      setStreamedText(payload.markdown_answer);
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        setErrorMsg(
          e instanceof Error
            ? e.message
            : "Could not reach LEGIT AI backend on FastAPI port 8000."
        );
      }
    } finally {
      setStreaming(false);
      abortRef.current = null;
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100 transition-colors">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-amber-500/20 bg-white/85 dark:bg-navy-950/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-6 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-amber-500/50 bg-amber-500/15 text-amber-600 dark:text-amber-300 font-bold">
              L
            </div>
            <div>
              <div className="text-base font-bold tracking-wider text-slate-900 dark:text-amber-200">
                LEGIT AI
              </div>
              <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500 dark:text-slate-400">
                Property-Mate Enterprise Intelligence
              </div>
            </div>
          </div>

          <nav className="flex items-center gap-2 sm:gap-3 text-xs font-semibold">
            <button
              onClick={() => setIsLight((v) => !v)}
              aria-label="Toggle light/dark mode"
              className="rounded-lg border border-slate-300 dark:border-amber-500/25 p-2 text-slate-700 dark:text-amber-200 hover:bg-amber-500/10"
            >
              {isLight ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
            <Link
              href="/auth"
              className="rounded-lg border border-slate-300 dark:border-amber-500/35 px-3.5 py-2 text-slate-800 dark:text-amber-200 hover:bg-amber-500/10"
            >
              Sign In
            </Link>
            <Link
              href="/auth?tab=register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-4 py-2 text-white hover:bg-amber-700 shadow-sm"
            >
              Get Started <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section with 3D Three.js Canvas */}
      <section className="relative overflow-hidden border-b border-slate-200 dark:border-amber-500/15">
        <div className="absolute inset-0 opacity-45 dark:opacity-55">
          <HeroScene3D isLight={isLight} />
        </div>

        <div className="relative z-10 mx-auto max-w-6xl px-4 sm:px-6 pt-12 pb-16">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="text-center max-w-4xl mx-auto"
          >
            <span className="inline-flex items-center gap-2 rounded-full border border-amber-500/40 bg-amber-500/10 px-4 py-1 text-xs font-bold uppercase tracking-widest text-amber-700 dark:text-amber-300">
              <Sparkles className="h-3.5 w-3.5" /> Evidence-Grounded Central AI · Zero Fabrication Policy
            </span>
            <h1 className="mt-5 text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-slate-900 dark:text-white leading-tight">
              Ask Anything. Verify Every{" "}
              <span className="text-amber-600 dark:text-amber-300">Property Record</span>.
            </h1>
            <p className="mt-4 text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto">
              LEGIT AI unifies unconstrained conversational reasoning with Property-Mate&apos;s
              27-section dossier engine, 12-category risk scoring, and 6-language forensic verification.
            </p>
          </motion.div>

          {/* Interactive Working Hero AI Console */}
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.08 }}
            className="mt-8 mx-auto max-w-4xl rounded-2xl border border-slate-200 dark:border-amber-500/30 bg-white/95 dark:bg-navy-900/95 p-4 sm:p-5 shadow-2xl backdrop-blur-xl"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-3 border-b border-slate-200 dark:border-slate-800 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                {PUBLIC_MODES.map((m) => (
                  <button
                    key={m}
                    onClick={() => setMode(m)}
                    className={`rounded-full px-3 py-1 font-semibold transition ${
                      mode === m
                        ? "bg-amber-600 text-white"
                        : "bg-slate-100 dark:bg-navy-950 text-slate-600 dark:text-slate-300 hover:bg-amber-500/15"
                    }`}
                  >
                    {m.replace(" Mode", "")}
                  </button>
                ))}
              </div>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                aria-label="Response language"
                className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-2.5 py-1 text-xs font-semibold text-slate-800 dark:text-amber-200"
              >
                {LANGUAGES.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAsk();
              }}
              className="flex flex-col sm:flex-row gap-2.5"
            >
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ask LEGIT AI any legal, property, financial, or technical question..."
                className="flex-1 rounded-xl border border-slate-300 dark:border-amber-500/30 bg-slate-50 dark:bg-navy-950 px-4 py-3 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-amber-500"
              />
              <div className="flex gap-2">
                {streaming ? (
                  <button
                    type="button"
                    onClick={() => abortRef.current?.abort()}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-4 py-3 text-xs font-bold text-white"
                  >
                    <Square className="h-3.5 w-3.5" /> Stop
                  </button>
                ) : (
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 rounded-xl bg-amber-600 px-5 py-3 text-xs font-bold text-white hover:bg-amber-700 shadow"
                  >
                    <Send className="h-3.5 w-3.5" /> Ask LEGIT AI
                  </button>
                )}
                <Link
                  href="/workspace"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 dark:border-amber-500/35 px-4 py-3 text-xs font-bold text-slate-800 dark:text-amber-200 hover:bg-amber-500/10"
                >
                  <UploadCloud className="h-4 w-4" /> Upload Deed
                </Link>
              </div>
            </form>

            {/* Example clickable prompts */}
            <div className="mt-3 flex flex-wrap gap-2">
              {EXAMPLE_PROMPTS.map((ex, i) => (
                <button
                  key={i}
                  onClick={() => handleAsk(ex)}
                  className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950/70 px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-300 hover:border-amber-500/50 transition"
                >
                  {ex}
                </button>
              ))}
            </div>

            {errorMsg && (
              <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-300">
                {errorMsg}
              </div>
            )}

            {(streamedText || result) && (
              <div className="mt-5 rounded-xl border border-slate-200 dark:border-amber-500/25 bg-slate-50 dark:bg-navy-950/90 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] border-b border-slate-200 dark:border-slate-800 pb-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-amber-500/15 px-2.5 py-0.5 font-bold text-amber-700 dark:text-amber-300">
                      {result?.answer_mode || mode}
                    </span>
                    {result && (
                      <>
                        <span className="text-slate-500 dark:text-slate-400">
                          Intent: <strong>{result.intent}</strong>
                        </span>
                        <span className="text-slate-500 dark:text-slate-400">
                          Confidence: <strong>{Math.round(result.calibrated_confidence * 100)}%</strong>
                        </span>
                        <span className="text-slate-500 dark:text-slate-400">
                          Processing: <strong>{result.processing_location}</strong>
                        </span>
                      </>
                    )}
                  </div>
                  <Link href="/workspace" className="font-bold text-amber-700 dark:text-amber-300 hover:underline">
                    Open Full Workspace →
                  </Link>
                </div>

                <div className="prose prose-sm dark:prose-invert max-w-none legal-prose">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{streamedText}</ReactMarkdown>
                </div>

                {result?.visual_payload?.financial_breakdown && (
                  <FinancialChart
                    title={result.visual_payload.financial_breakdown.title}
                    series={result.visual_payload.financial_breakdown.series}
                  />
                )}

                {result?.external_links && result.external_links.length > 0 && (
                  <div className="pt-2 border-t border-slate-200 dark:border-slate-800 flex flex-wrap gap-2">
                    {result.external_links.map((lnk, idx) => (
                      <a
                        key={idx}
                        href={lnk.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-[11px] text-blue-700 dark:text-blue-300 hover:underline"
                      >
                        {lnk.title} <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            )}

            {providerDisclosure && (
              <p className="mt-3 text-[11px] text-slate-500 dark:text-slate-400">
                {providerDisclosure}
              </p>
            )}
          </motion.div>
        </div>
      </section>

      {/* Interactive Geospatial & Buffer Map Hub Showcase */}
      <section className="mx-auto max-w-6xl px-4 sm:px-6 pt-12 pb-2 space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/35 bg-amber-500/10 px-3 py-0.5 text-[11px] font-bold uppercase tracking-widest text-amber-300">
              <MapPin className="h-3.5 w-3.5" /> Interactive HiDPI GIS Engine
            </span>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold text-white">
              Geospatial &amp; Buffer Map Hub
            </h2>
            <p className="mt-1 text-sm text-slate-300 max-w-2xl">
              Switch basemaps, pan &amp; zoom, inspect distance vectors, and compare an Ideal Approved Indiranagar site
              against a Bellandur Lake + Sewage Drain restricted parcel.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setGeoSample("ideal")}
              className={`rounded-xl px-4 py-2 text-xs font-bold border transition ${
                geoSample === "ideal"
                  ? "border-emerald-400 bg-emerald-500/20 text-emerald-200"
                  : "border-slate-700 bg-navy-900 text-slate-300 hover:border-emerald-500/50"
              }`}
            >
              Ideal Sample (Indiranagar · 96/100)
            </button>
            <button
              onClick={() => setGeoSample("risky")}
              className={`rounded-xl px-4 py-2 text-xs font-bold border transition ${
                geoSample === "risky"
                  ? "border-red-400 bg-red-500/20 text-red-200"
                  : "border-slate-700 bg-navy-900 text-slate-300 hover:border-red-500/50"
              }`}
            >
              Non-Ideal Risk (Bellandur Lake/Drain · 26/100)
            </button>
          </div>
        </div>

        <PropertyMap
          feasibility={geoSample === "ideal" ? DEMO_IDEAL_FEASIBILITY : DEMO_RISKY_FEASIBILITY}
          title={geoSample === "ideal" ? "Indiranagar Approved A-Khata Parcel" : "Yamalur / Bellandur High-Risk Parcel"}
        />
      </section>

      {/* Capabilities & Report Previews */}
      <section className="mx-auto max-w-6xl px-4 sm:px-6 py-14 grid gap-6 md:grid-cols-3">
        {[
          {
            icon: Brain,
            title: "Four Transparent Intelligence Modes",
            desc: "Switch cleanly between Property-Mate Grounded, Verified Research, General Intelligence, and Combined Intelligence with source-cited clarity.",
          },
          {
            icon: FileSearch,
            title: "7-Section Dossier & Buy-Feasibility Maps",
            desc: "Drop Sale Deeds, Mother Deeds, Khata, or ECs inside chat to score Buy-Feasibility (0–100), extract Lat/Lon coordinates, check Lake & Sewage Drains, and export reports.",
          },
          {
            icon: ShieldCheck,
            title: "Argon2id & Zero-Leakage Privacy",
            desc: "Strict tenant isolation, SHA-256 hash-chained audit logs, upload script scanning, and explicit user opt-in before external processing.",
          },
        ].map((card, i) => (
          <div
            key={i}
            className="rounded-2xl border border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900/75 p-6 shadow-sm"
          >
            <card.icon className="h-6 w-6 text-amber-600 dark:text-amber-400" />
            <h2 className="mt-3 text-lg font-bold text-slate-900 dark:text-white">{card.title}</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
              {card.desc}
            </p>
          </div>
        ))}
      </section>

      {/* Privacy & Architecture Footer */}
      <footer className="border-t border-slate-200 dark:border-amber-500/15 bg-white dark:bg-navy-900/50 py-8 px-4 sm:px-6 text-xs text-slate-600 dark:text-slate-400">
        <div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Lock className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            <span>
              <strong>Property-Mate Enterprise + LEGIT AI</strong> · Calibrated Pure-NumPy ML ·
              Evidence-Grounded (Never fabricates title certificates)
            </span>
          </div>
          <div className="flex items-center gap-4">
            <span className="inline-flex items-center gap-1">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> 6 Indian Languages
            </span>
            <Link href="/workspace" className="font-bold text-amber-600 dark:text-amber-300 hover:underline">
              Launch LEGIT AI Workspace →
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

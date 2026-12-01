"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  Compass,
  ExternalLink,
  FileSearch,
  Lock,
  Send,
  ShieldCheck,
  Sparkles,
  Square,
  UploadCloud,
} from "lucide-react";
import type { AnswerMode, LegitQueryResult } from "@/lib/types";
import { getCapabilities, streamPublicAsk } from "@/lib/api";

const EXAMPLE_PROMPTS = [
  "What is the difference between Sale Deed and Agreement of Sale under Section 54?",
  "Compare A-Khata vs B-Khata vs E-Khata in Karnataka property due diligence",
  "How does Property-Mate flag critical legal blockers and missing evidence?",
  "Calculate EMI for 65 lakhs at 8.5% for 20 years",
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
            : "Could not reach LEGIT AI backend on FastAPI."
        );
      }
    } finally {
      setStreaming(false);
      abortRef.current = null;
    }
  }

  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Institutional Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-6 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-amber-700/40 bg-amber-50 text-amber-800 font-bold serif-heading">
              P
            </div>
            <div>
              <div className="text-base font-bold tracking-wider text-slate-900 serif-heading">
                PROPERTY-MATE ENTERPRISE
              </div>
              <div className="text-[10.5px] uppercase tracking-[0.18em] text-slate-500">
                Analyze · Verify · Trust · Powered by LEGIT AI
              </div>
            </div>
          </div>

          <nav className="hidden md:flex items-center gap-5 text-xs font-semibold text-slate-700">
            <Link href="/" className="text-amber-800 font-bold">Home</Link>
            <Link href="/workspace?view=investigate" className="hover:text-amber-800">Investigate Property</Link>
            <Link href="/workspace?view=reports" className="hover:text-amber-800">Intelligence Reports</Link>
            <Link href="/workspace?view=library" className="hover:text-amber-800">Document Library</Link>
            <Link href="/workspace?view=legit-ai" className="hover:text-amber-800">LEGIT AI</Link>
            <Link href="/workspace?view=security" className="hover:text-amber-800">Security &amp; Account</Link>
          </nav>

          <div className="flex items-center gap-2.5 text-xs font-semibold">
            <Link
              href="/auth"
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-slate-800 hover:border-amber-700"
            >
              Sign In
            </Link>
            <Link
              href="/auth?tab=register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-white hover:bg-slate-800"
            >
              Get Started <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Clean White & Alabaster Editorial Hero */}
      <section className="border-b border-slate-200 bg-gradient-to-b from-slate-50 via-white to-white">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 pt-12 pb-16">
          <div className="text-center max-w-4xl mx-auto">
            <span className="inline-flex items-center gap-2 rounded-full border border-amber-700/30 bg-amber-50 px-4 py-1 text-xs font-bold uppercase tracking-widest text-amber-800">
              <Sparkles className="h-3.5 w-3.5" /> Evidence-Driven Indian Property Due Diligence · Zero Fabrication
            </span>
            <h1 className="mt-5 text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-slate-900 serif-heading leading-tight">
              Investigate Every Record Before You Buy.
            </h1>
            <p className="mt-4 text-base sm:text-lg text-slate-600 max-w-3xl mx-auto leading-relaxed">
              <strong>LEGIT AI</strong> unifies document forensics, 10-section legal and chain-of-title analysis,
              automated error &amp; contradiction detection, and an actionable Closing Clearance Protocol across 6 Indian languages.
            </p>
          </div>

          {/* Interactive LEGIT AI Console */}
          <div className="mt-9 mx-auto max-w-4xl rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                {PUBLIC_MODES.map((m) => (
                  <button
                    key={m}
                    onClick={() => setMode(m)}
                    className={`rounded-full px-3 py-1 font-semibold transition border ${
                      mode === m
                        ? "border-amber-700 bg-amber-50 text-amber-900"
                        : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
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
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-800"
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
                placeholder="Ask LEGIT AI any Indian property law, document, financial, or due diligence question..."
                className="flex-1 rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 focus:border-amber-700 focus:bg-white focus:outline-none"
              />
              <div className="flex gap-2">
                {streaming ? (
                  <button
                    type="button"
                    onClick={() => abortRef.current?.abort()}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-red-700 px-4 py-3 text-xs font-bold text-white"
                  >
                    <Square className="h-3.5 w-3.5" /> Stop
                  </button>
                ) : (
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-5 py-3 text-xs font-bold text-white hover:bg-slate-800"
                  >
                    <Send className="h-3.5 w-3.5" /> Ask LEGIT AI
                  </button>
                )}
                <Link
                  href="/workspace?view=investigate"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-amber-700/40 bg-amber-50 px-4 py-3 text-xs font-bold text-amber-900 hover:bg-amber-100"
                >
                  <UploadCloud className="h-4 w-4" /> Investigate Documents
                </Link>
              </div>
            </form>

            <div className="flex flex-wrap gap-2">
              {EXAMPLE_PROMPTS.map((ex, i) => (
                <button
                  key={i}
                  onClick={() => handleAsk(ex)}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-left text-xs text-slate-700 hover:border-amber-700/50 transition"
                >
                  {ex}
                </button>
              ))}
            </div>

            {errorMsg && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-800">
                {errorMsg}
              </div>
            )}

            {(streamedText || result) && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] border-b border-slate-200 pb-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 font-bold text-amber-900">
                      {result?.answer_mode || mode}
                    </span>
                    {result && (
                      <>
                        <span className="text-slate-600">
                          Intent: <strong>{result.intent}</strong>
                        </span>
                        <span className="text-slate-600">
                          Confidence: <strong>{Math.round(result.calibrated_confidence * 100)}%</strong>
                        </span>
                        <span className="text-slate-600">
                          Processing: <strong>{result.processing_location}</strong>
                        </span>
                      </>
                    )}
                  </div>
                  <Link href="/workspace" className="font-bold text-amber-800 hover:underline">
                    Open Workspace →
                  </Link>
                </div>

                <div className="prose prose-sm max-w-none legal-prose text-slate-800">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{streamedText}</ReactMarkdown>
                </div>

                {result?.external_links && result.external_links.length > 0 && (
                  <div className="pt-2 border-t border-slate-200 flex flex-wrap gap-2">
                    {result.external_links.map((lnk, idx) => (
                      <a
                        key={idx}
                        href={lnk.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] text-amber-800 hover:underline"
                      >
                        {lnk.title} <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            )}

            {providerDisclosure && (
              <p className="text-[11px] text-slate-500">{providerDisclosure}</p>
            )}
          </div>
        </div>
      </section>

      {/* Core Institutional Capabilities (Clean 4-Card Row, Zero 3D/Clutter) */}
      <section className="mx-auto max-w-6xl px-4 sm:px-6 py-14 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: FileSearch,
            title: "Strict 10-Section Report",
            desc: "Document forensics, title chain, encumbrances, govt records, transaction chronology, survey boundaries, litigation, risks, and decision intelligence.",
          },
          {
            icon: Brain,
            title: "Closing Action & Risk Blockers",
            desc: "Automatically flags critical deal blockers (B-Khata, unreleased mortgages, litigation, party/survey conflicts) with an advocate closing checklist.",
          },
          {
            icon: Compass,
            title: "Full Error & Portal Honesty",
            desc: "Detects date, party, survey, litigation, Khata, and encumbrance conflicts with exact page citations, while clearly separating uploaded records from official portals.",
          },
          {
            icon: ShieldCheck,
            title: "Argon2id & Zero-Leakage Audit",
            desc: "Tenant-isolated workspaces, upload script checks, consent-gated cloud AI, and multi-format canonical exports (PDF, 9-sheet XLSX, HTML, JSON, CSV).",
          },
        ].map((card, i) => (
          <div key={i} className="rounded-xl border border-slate-200 bg-slate-50/70 p-5">
            <card.icon className="h-5 w-5 text-amber-800" />
            <h2 className="mt-3 text-base font-bold text-slate-900 serif-heading">{card.title}</h2>
            <p className="mt-2 text-xs text-slate-600 leading-relaxed">{card.desc}</p>
          </div>
        ))}
      </section>

      {/* Institutional Footer */}
      <footer className="border-t border-slate-200 bg-slate-50 py-8 px-4 sm:px-6 text-xs text-slate-600">
        <div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Lock className="h-4 w-4 text-amber-800" />
            <span>
              <strong>Property-Mate Enterprise + LEGIT AI</strong> · Calibrated NumPy &amp; Evidence Grounding ·
              Does not replace a qualified property advocate or government title certificate.
            </span>
          </div>
          <div className="flex items-center gap-4">
            <span className="inline-flex items-center gap-1">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" /> 6 Indian Languages
            </span>
            <Link href="/workspace" className="font-bold text-amber-800 hover:underline">
              Open Workspace →
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

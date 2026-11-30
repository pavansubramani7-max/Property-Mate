"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertTriangle,
  Copy,
  Database,
  Download,
  Edit3,
  FileCheck2,
  FilePlus2,
  FolderOpen,
  Lock,
  LogOut,
  Mic,
  MicOff,
  Plus,
  RefreshCw,
  Search,
  Send,
  Shield,
  Square,
  Trash2,
  UploadCloud,
} from "lucide-react";
import type {
  AnswerMode,
  AuthUser,
  Conversation,
  ConversationMessage,
  GovernmentPortalRecord,
  InvestigationJob,
  InvestigationRecord,
  ModelRegistryItem,
} from "@/lib/types";
import {
  clearAuthSession,
  createConversation,
  createSampleInvestigation,
  createSyntheticCaseInvestigation,
  deleteConversation,
  deleteInvestigation,
  editAndRegenerateMessage,
  getAuthSession,
  getConversationMessages,
  getGeospatialIntegrations,
  getInvestigation,
  getJobStatus,
  getModelRegistry,
  listConversations,
  listInvestigations,
  logoutAccount,
  streamConversationMessage,
  submitInvestigationJob,
  updateConversation,
} from "@/lib/api";
import DossierViewer from "@/components/DossierViewer";
import PropertyGeoMap from "@/components/PropertyGeoMap";

const ALL_MODES: AnswerMode[] = [
  "Combined Intelligence Mode",
  "Property-Mate Grounded Mode",
  "Verified Research Mode",
  "General Intelligence Mode",
];

const ALL_LANGS = [
  "English",
  "ಕನ್ನಡ (Kannada)",
  "हिन्दी (Hindi)",
  "தமிழ் (Tamil)",
  "తెలుగు (Telugu)",
  "മലയാളം (Malayalam)",
];

type NavView = "investigate" | "reports" | "library" | "legit-ai" | "security";

export default function WorkspacePage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [activeView, setActiveView] = useState<NavView>("investigate");

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConv, setActiveConv] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [convSearch, setConvSearch] = useState("");
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameText, setRenameText] = useState("");

  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([]);
  const [activeInv, setActiveInv] = useState<InvestigationRecord | null>(null);
  const [activeJob, setActiveJob] = useState<InvestigationJob | null>(null);

  const [models, setModels] = useState<ModelRegistryItem[]>([]);
  const [portals, setPortals] = useState<GovernmentPortalRecord[]>([]);

  const [input, setInput] = useState("");
  const [overrideLat, setOverrideLat] = useState("");
  const [overrideLon, setOverrideLon] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [streamingDelta, setStreamingDelta] = useState("");
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [statusError, setStatusError] = useState("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [editingMsgId, setEditingMsgId] = useState<string | null>(null);
  const [listening, setListening] = useState(false);

  const abortRef = useRef<AbortController | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const sess = getAuthSession();
    if (!sess.token || !sess.user) {
      router.replace("/auth");
      return;
    }
    setUser(sess.user);
    const params = new URLSearchParams(window.location.search);
    const v = params.get("view") as NavView | null;
    if (v && ["investigate", "reports", "library", "legit-ai", "security"].includes(v)) {
      setActiveView(v);
    }
    bootstrapWorkspace();
  }, [router]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingDelta]);

  async function bootstrapWorkspace() {
    try {
      const [convs, invs] = await Promise.all([listConversations(), listInvestigations()]);
      setInvestigations(invs);
      let cur = convs[0];
      if (!cur) {
        cur = await createConversation({ title: "Property Investigation Thread" });
        setConversations([cur]);
      } else {
        setConversations(convs);
      }
      await selectConversation(cur.id, invs);
      getModelRegistry().then(setModels).catch(() => {});
      getGeospatialIntegrations().then(setPortals).catch(() => {});
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Session error";
      if (msg.includes("401")) {
        clearAuthSession();
        router.replace("/auth");
      } else {
        setStatusError(msg);
      }
    }
  }

  async function selectConversation(convId: string, invList?: InvestigationRecord[]) {
    const data = await getConversationMessages(convId);
    setActiveConv(data.conversation);
    setMessages(data.messages);
    const pinId = data.conversation.pinned_investigation_id;
    if (pinId) {
      const full = await getInvestigation(pinId);
      setActiveInv(full);
    } else if ((invList || investigations).length > 0 && !activeInv) {
      const full = await getInvestigation((invList || investigations)[0].investigation_id);
      setActiveInv(full);
    }
  }

  async function handleNewChat() {
    const conv = await createConversation({
      title: "Property Investigation Thread",
      answer_mode: activeConv?.answer_mode || "Combined Intelligence Mode",
      language: activeConv?.language || "English",
    });
    const list = await listConversations(convSearch);
    setConversations(list);
    setActiveConv(conv);
    setMessages([]);
  }

  async function handleRenameSubmit(convId: string) {
    if (!renameText.trim()) return;
    const upd = await updateConversation(convId, { title: renameText.trim() });
    setRenamingId(null);
    setConversations((prev) => prev.map((c) => (c.id === convId ? upd : c)));
    if (activeConv?.id === convId) setActiveConv(upd);
  }

  async function handleDeleteConv(convId: string) {
    await deleteConversation(convId);
    const list = await listConversations(convSearch);
    setConversations(list);
    if (activeConv?.id === convId) {
      if (list[0]) await selectConversation(list[0].id);
      else await handleNewChat();
    }
  }

  async function handleUploadFiles(fileList: FileList | File[]) {
    const arr = Array.from(fileList);
    if (!arr.length || !activeConv) return;
    setUploading(true);
    setStatusError("");
    try {
      const latNum = overrideLat.trim() ? Number(overrideLat.trim()) : undefined;
      const lonNum = overrideLon.trim() ? Number(overrideLon.trim()) : undefined;
      const job = await submitInvestigationJob(
        arr,
        activeConv.language,
        activeConv.id,
        Number.isFinite(latNum) ? latNum : undefined,
        Number.isFinite(lonNum) ? lonNum : undefined
      );
      setActiveJob(job);

      // Poll durable background job until complete
      let current = job;
      for (let i = 0; i < 45; i++) {
        if (current.status === "COMPLETED" || current.status === "FAILED") break;
        await new Promise((r) => setTimeout(r, 800));
        current = await getJobStatus(job.id);
        setActiveJob(current);
      }
      if (current.status === "FAILED") {
        throw new Error(current.error_message || "Background investigation failed.");
      }
      if (current.investigation_id) {
        const inv = await getInvestigation(current.investigation_id);
        setActiveInv(inv);
        setInvestigations(await listInvestigations());
        setActiveView("reports");
      }
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Upload & background job failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleRunCase(kind: "sample" | "green_meadows" | "lakeview_enclave") {
    if (!activeConv) return;
    setUploading(true);
    setStatusError("");
    try {
      const inv =
        kind === "sample"
          ? await createSampleInvestigation(activeConv.language, activeConv.id)
          : await createSyntheticCaseInvestigation(kind, activeConv.language, activeConv.id);
      setActiveInv(inv);
      setInvestigations(await listInvestigations());
      setActiveConv(await updateConversation(activeConv.id, { pinned_investigation_id: inv.investigation_id }));
      setActiveView("reports");
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Case execution failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSendPrompt(overrideText?: string) {
    const q = (overrideText ?? input).trim();
    if (!q || !activeConv || streaming) return;
    setStatusError("");

    if (editingMsgId) {
      setStreaming(true);
      try {
        await editAndRegenerateMessage(activeConv.id, editingMsgId, q, activeConv.answer_mode, activeConv.language);
        setEditingMsgId(null);
        setInput("");
        await selectConversation(activeConv.id);
      } catch (e) {
        setStatusError(e instanceof Error ? e.message : "Failed to edit message");
      } finally {
        setStreaming(false);
      }
      return;
    }

    const optimisticUser: ConversationMessage = {
      id: `tmp_${Date.now()}`,
      conversation_id: activeConv.id,
      role: "user",
      content: q,
      answer_mode: activeConv.answer_mode,
      intent: "",
      citations: [],
      confidence: 0,
      evidence_coverage: 0,
      facts: [],
      inferences: [],
      warnings: [],
      follow_ups: [],
      visual_payload: {},
      provider_used: "",
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setInput("");
    setStreaming(true);
    setStreamingDelta("");

    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      await streamConversationMessage(
        activeConv.id,
        {
          question: q,
          answer_mode: activeConv.answer_mode,
          preferred_language: activeConv.language,
          investigation_id: activeInv?.investigation_id || activeConv.pinned_investigation_id || undefined,
          external_ai_consent: Boolean(activeConv.external_ai_consent),
        },
        (delta) => setStreamingDelta((prev) => prev + delta),
        ctrl.signal
      );
      await selectConversation(activeConv.id);
      setConversations(await listConversations(convSearch));
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        setStatusError(e instanceof Error ? e.message : "LEGIT AI error.");
      }
    } finally {
      setStreaming(false);
      setStreamingDelta("");
      abortRef.current = null;
    }
  }

  function toggleVoiceInput() {
    const Win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        start: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        start: () => void;
      };
    };
    const Rec = Win.SpeechRecognition || Win.webkitSpeechRecognition;
    if (!Rec) {
      setStatusError("Voice input is not supported in this browser environment.");
      return;
    }
    const rec = new Rec();
    rec.lang = "en-IN";
    rec.onresult = (ev) => {
      const t = ev.results?.[0]?.[0]?.transcript || "";
      if (t) setInput((p) => (p ? `${p} ${t}` : t));
    };
    rec.onend = () => setListening(false);
    setListening(true);
    rec.start();
  }

  if (!user) return null;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* Unified Institutional Product Navigation (6 Canonical Items + Sign Out) */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white no-print">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-amber-700/40 bg-amber-50 text-amber-800 font-bold serif-heading">
              P
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 serif-heading">PROPERTY-MATE ENTERPRISE</div>
              <div className="text-[10px] uppercase tracking-widest text-slate-500">
                {user.full_name} · {user.role_label}
              </div>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5 text-xs font-semibold">
            <Link href="/" className="rounded-lg px-3 py-1.5 text-slate-600 hover:bg-slate-100">
              Home
            </Link>
            {(
              [
                { id: "investigate", label: "Investigate Property" },
                { id: "reports", label: "Intelligence Reports" },
                { id: "library", label: "Document Library" },
                { id: "legit-ai", label: "LEGIT AI" },
                { id: "security", label: "Security & Account" },
              ] as { id: NavView; label: string }[]
            ).map((nav) => (
              <button
                key={nav.id}
                onClick={() => setActiveView(nav.id)}
                className={`rounded-lg px-3 py-1.5 transition ${
                  activeView === nav.id
                    ? "bg-amber-50 border border-amber-700/40 text-amber-900 font-bold"
                    : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                {nav.label}
              </button>
            ))}
            <button
              onClick={async () => {
                await logoutAccount();
                router.replace("/auth");
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-slate-700 hover:bg-red-50 hover:text-red-700"
            >
              <LogOut className="h-3.5 w-3.5" /> Sign Out
            </button>
          </nav>
        </div>
      </header>

      <div className="mx-auto w-full max-w-7xl flex-1 px-4 sm:px-6 py-6 space-y-5">
        {statusError && (
          <div className="flex items-center justify-between rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-900">
            <span>{statusError}</span>
            <button onClick={() => setStatusError("")} className="font-bold">✕</button>
          </div>
        )}

        {/* VIEW 1: INVESTIGATE PROPERTY */}
        {activeView === "investigate" && (
          <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                if (e.dataTransfer.files?.length) handleUploadFiles(e.dataTransfer.files);
              }}
              className={`rounded-2xl border-2 border-dashed p-8 text-center transition ${
                dragOver ? "border-amber-700 bg-amber-50/70" : "border-slate-300 bg-white"
              }`}
            >
              <UploadCloud className="h-10 w-10 mx-auto text-amber-700" />
              <h1 className="mt-3 text-2xl font-bold text-slate-900 serif-heading">
                Investigate Property Documents
              </h1>
              <p className="mt-2 text-xs text-slate-600 max-w-xl mx-auto">
                Drag &amp; drop Sale Deeds, Mother Deeds, Encumbrance Certificates, RTC / Pahani, Khata,
                Tax Receipts, or Layout Plans (PDF, DOCX, JPG, PNG, TIFF). Malware checks run automatically.
              </p>

              <div className="mt-5 mx-auto max-w-md grid grid-cols-2 gap-3 text-left">
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">Optional Latitude Override</label>
                  <input
                    value={overrideLat}
                    onChange={(e) => setOverrideLat(e.target.value)}
                    placeholder="e.g. 12.9712"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">Optional Longitude Override</label>
                  <input
                    value={overrideLon}
                    onChange={(e) => setOverrideLon(e.target.value)}
                    placeholder="e.g. 77.6495"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  />
                </div>
              </div>

              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.docx,.png,.jpg,.jpeg,.tif,.tiff"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files?.length) handleUploadFiles(e.target.files);
                  e.target.value = "";
                }}
              />

              <div className="mt-6 flex flex-wrap justify-center gap-2.5">
                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                  className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-xs font-bold text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  <UploadCloud className="h-4 w-4" /> Select &amp; Run Investigation
                </button>
                <button
                  onClick={() => handleRunCase("sample")}
                  disabled={uploading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-xs font-bold text-slate-800 hover:bg-slate-100"
                >
                  <FilePlus2 className="h-4 w-4 text-amber-700" /> Sample Sale Deed
                </button>
              </div>

              {activeJob && (
                <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-3 text-left text-xs">
                  <div className="flex justify-between font-semibold text-slate-800">
                    <span>Job {activeJob.id} · {activeJob.status}</span>
                    <span>{activeJob.progress_pct}%</span>
                  </div>
                  <div className="mt-1 text-slate-600">{activeJob.stage_label}</div>
                </div>
              )}
            </div>

            {/* Synthetic Test Case Testing Lab (Part 8) */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-4 shadow-sm">
              <div className="text-xs font-bold uppercase tracking-widest text-amber-800">
                Sample Document Testing Lab
              </div>
              <h2 className="text-xl font-bold text-slate-900 serif-heading">
                Benchmark Synthetic Cases
              </h2>
              <p className="text-xs text-slate-600 leading-relaxed">
                Evaluate the full NLP, Temporal Contradiction, Geospatial Screening, and Suitability Engine on permanently structured synthetic test cases.
              </p>

              <div className="space-y-3">
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-2">
                  <div className="text-xs font-bold text-emerald-900">CASE A · GREEN MEADOWS (Ideal Documentary Bundle)</div>
                  <p className="text-[11px] text-emerald-800">
                    14 internally consistent synthetic PDFs: Mother Deed (1991), Sale Deed (2025), 34-yr Nil EC, RTC, Mutation, A-Khata, Tax Receipts, DC Conversion, Layout Plan &amp; Survey Sketch.
                  </p>
                  <button
                    onClick={() => handleRunCase("green_meadows")}
                    disabled={uploading}
                    className="rounded-lg bg-emerald-700 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-emerald-800"
                  >
                    Run Green Meadows Case
                  </button>
                </div>

                <div className="rounded-xl border border-red-200 bg-red-50/50 p-4 space-y-2">
                  <div className="text-xs font-bold text-red-900">CASE B · LAKEVIEW ENCLAVE (High-Risk Defective Bundle)</div>
                  <p className="text-[11px] text-red-800">
                    Planted defects: missing Mother Deed, impossible date sequence, 3 seller discrepancies, unreleased mortgage, B-Khata, conflicting surveys, boundary discrepancy &amp; drain proximity.
                  </p>
                  <button
                    onClick={() => handleRunCase("lakeview_enclave")}
                    disabled={uploading}
                    className="rounded-lg bg-red-700 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-red-800"
                  >
                    Run Lakeview Enclave Case
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 2: INTELLIGENCE REPORTS (10 SECTIONS) */}
        {activeView === "reports" && (
          <div className="space-y-4">
            {activeInv ? (
              <DossierViewer investigation={activeInv} />
            ) : (
              <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center space-y-3">
                <FileCheck2 className="h-9 w-9 mx-auto text-amber-700" />
                <h2 className="text-xl font-bold text-slate-900 serif-heading">No Active Intelligence Report Selected</h2>
                <p className="text-xs text-slate-600">
                  Upload property records or select an existing investigation from the Document Library.
                </p>
                <button
                  onClick={() => setActiveView("investigate")}
                  className="rounded-xl bg-slate-900 px-5 py-2 text-xs font-bold text-white"
                >
                  Go to Investigate Property
                </button>
              </div>
            )}
          </div>
        )}

        {/* VIEW 3: DOCUMENT LIBRARY */}
        {activeView === "library" && (
          <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
              <div>
                <h2 className="text-xl font-bold text-slate-900 serif-heading flex items-center gap-2">
                  <FolderOpen className="h-5 w-5 text-amber-700" /> Tenant Document Library &amp; Investigations
                </h2>
                <p className="text-xs text-slate-600">
                  Isolated exclusively to authenticated user <strong>{user.username}</strong>.
                </p>
              </div>
              <button
                onClick={() => setActiveView("investigate")}
                className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-bold text-white"
              >
                + New Investigation
              </button>
            </div>

            {investigations.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">No investigations stored for your account yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-100 text-slate-800 border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Investigation ID</th>
                      <th className="px-3 py-2 font-semibold">Documents</th>
                      <th className="px-3 py-2 font-semibold">Property Classification</th>
                      <th className="px-3 py-2 font-semibold">Recommendation / Outcome</th>
                      <th className="px-3 py-2 font-semibold">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {investigations.map((inv) => (
                      <tr key={inv.investigation_id} className="hover:bg-slate-50">
                        <td className="px-3 py-2.5 font-mono font-bold text-amber-800">{inv.investigation_id}</td>
                        <td className="px-3 py-2.5 font-medium text-slate-900">{inv.title}</td>
                        <td className="px-3 py-2.5 text-slate-700">{inv.property_classification}</td>
                        <td className="px-3 py-2.5 text-slate-700">
                          {String(inv.summary?.recommendation || inv.outcome)}
                        </td>
                        <td className="px-3 py-2.5 flex items-center gap-2">
                          <button
                            onClick={async () => {
                              const full = await getInvestigation(inv.investigation_id);
                              setActiveInv(full);
                              setActiveView("reports");
                            }}
                            className="rounded bg-amber-50 border border-amber-700/30 px-2.5 py-1 font-semibold text-amber-900"
                          >
                            Open Report
                          </button>
                          <button
                            onClick={async () => {
                              await deleteInvestigation(inv.investigation_id);
                              if (activeInv?.investigation_id === inv.investigation_id) setActiveInv(null);
                              setInvestigations(await listInvestigations());
                            }}
                            className="rounded p-1 text-slate-500 hover:text-red-700"
                            aria-label="Delete investigation"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* VIEW 4: LEGIT AI CONVERSATIONAL INTELLIGENCE */}
        {activeView === "legit-ai" && (
          <div className="grid gap-5 lg:grid-cols-[270px_1fr]">
            <aside className="rounded-2xl border border-slate-200 bg-white p-3.5 space-y-3 h-fit">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-700">Conversations</span>
                <button
                  onClick={handleNewChat}
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-bold text-white"
                >
                  <Plus className="h-3.5 w-3.5" /> New
                </button>
              </div>
              <div className="relative">
                <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                <input
                  value={convSearch}
                  onChange={async (e) => {
                    setConvSearch(e.target.value);
                    setConversations(await listConversations(e.target.value));
                  }}
                  placeholder="Search threads..."
                  className="w-full rounded-lg border border-slate-300 pl-8 pr-2 py-1 text-xs"
                />
              </div>
              <div className="space-y-1 max-h-96 overflow-y-auto">
                {conversations.map((c) => (
                  <div
                    key={c.id}
                    onClick={() => selectConversation(c.id)}
                    className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs cursor-pointer ${
                      activeConv?.id === c.id ? "bg-amber-50 border border-amber-700/30 font-bold" : "hover:bg-slate-50"
                    }`}
                  >
                    {renamingId === c.id ? (
                      <input
                        autoFocus
                        value={renameText}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) => setRenameText(e.target.value)}
                        onBlur={() => handleRenameSubmit(c.id)}
                        onKeyDown={(e) => e.key === "Enter" && handleRenameSubmit(c.id)}
                        className="w-full rounded border border-amber-700 px-1.5 py-0.5 text-xs"
                      />
                    ) : (
                      <span className="truncate flex-1">{c.title}</span>
                    )}
                    <div className="flex gap-1 opacity-0 group-hover:opacity-100">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setRenamingId(c.id);
                          setRenameText(c.title);
                        }}
                        aria-label="Rename conversation"
                      >
                        <Edit3 className="h-3 w-3 text-slate-500" />
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteConv(c.id);
                        }}
                        aria-label="Delete conversation"
                      >
                        <Trash2 className="h-3 w-3 text-slate-500 hover:text-red-700" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </aside>

            <section className="rounded-2xl border border-slate-200 bg-white flex flex-col min-h-[560px]">
              <div className="border-b border-slate-200 p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={activeConv?.answer_mode || "Combined Intelligence Mode"}
                    onChange={async (e) => {
                      if (!activeConv) return;
                      setActiveConv(await updateConversation(activeConv.id, { answer_mode: e.target.value as AnswerMode }));
                    }}
                    className="rounded-lg border border-amber-700/40 bg-amber-50 px-2.5 py-1 font-semibold text-amber-900"
                  >
                    {ALL_MODES.map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                  <select
                    value={activeConv?.language || "English"}
                    onChange={async (e) => {
                      if (!activeConv) return;
                      setActiveConv(await updateConversation(activeConv.id, { language: e.target.value }));
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 font-semibold"
                  >
                    {ALL_LANGS.map((l) => (
                      <option key={l} value={l}>{l}</option>
                    ))}
                  </select>
                </div>
                <span className="text-slate-600">
                  Grounded Investigation: <strong>{activeInv ? activeInv.investigation_id : "None"}</strong>
                </span>
              </div>

              <div className="flex-1 p-5 space-y-4 overflow-y-auto max-h-[480px]">
                {messages.length === 0 && (
                  <div className="text-center py-8 space-y-3">
                    <h2 className="text-xl font-bold text-slate-900 serif-heading">LEGIT AI Central Property Assistant</h2>
                    <p className="text-xs text-slate-600 max-w-lg mx-auto">
                      Ask about purchase suitability, seller mismatches, unreleased mortgages, survey number conflicts, lake/drain proximity, missing documents, or general Indian property law.
                    </p>
                    <div className="flex flex-wrap justify-center gap-2">
                      {[
                        "Is this property safe to purchase?",
                        "Why has the purchase suitability score decreased?",
                        "How far is the nearest lake from this property?",
                        "Does the uploaded document show any government land restriction?",
                      ].map((sampleQ) => (
                        <button
                          key={sampleQ}
                          onClick={() => handleSendPrompt(sampleQ)}
                          className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs hover:border-amber-700"
                        >
                          {sampleQ}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {messages.map((m, idx) => (
                  <div
                    key={m.id}
                    className={`rounded-xl border p-4 text-xs ${
                      m.role === "user" ? "border-amber-200 bg-amber-50/40" : "border-slate-200 bg-slate-50/60"
                    }`}
                  >
                    <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-200">
                      <span className="font-bold uppercase tracking-wider text-amber-800">
                        {m.role === "user" ? user.full_name : `LEGIT AI · ${m.answer_mode}`}
                      </span>
                      <div className="flex gap-2">
                        {m.role === "assistant" && (
                          <>
                            <button
                              onClick={() => {
                                navigator.clipboard?.writeText(m.content);
                                setCopiedId(m.id);
                                setTimeout(() => setCopiedId(null), 1500);
                              }}
                              className="inline-flex items-center gap-1 text-slate-600 hover:text-slate-900"
                            >
                              <Copy className="h-3 w-3" /> {copiedId === m.id ? "Copied" : "Copy"}
                            </button>
                            {idx > 0 && messages[idx - 1]?.role === "user" && (
                              <button
                                onClick={() => handleSendPrompt(messages[idx - 1].content)}
                                className="inline-flex items-center gap-1 text-slate-600 hover:text-slate-900"
                              >
                                <RefreshCw className="h-3 w-3" /> Regenerate
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    </div>

                    <div className="prose prose-sm max-w-none legal-prose text-slate-800">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                    </div>

                    {m.warnings?.length > 0 && (
                      <div className="mt-2 space-y-1">
                        {m.warnings.map((w, wi) => (
                          <div key={wi} className="flex items-start gap-1.5 rounded bg-red-50 border border-red-200 p-2 text-red-900">
                            <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                            <span>{w}</span>
                          </div>
                        ))}
                      </div>
                    )}

                    {m.citations?.length > 0 && (
                      <details className="mt-2 rounded-lg border border-slate-200 bg-white p-2.5">
                        <summary className="cursor-pointer font-bold text-amber-800">
                          Evidence Citations ({m.citations.length})
                        </summary>
                        <div className="mt-2 space-y-1.5">
                          {m.citations.map((c, ci) => (
                            <div key={ci} className="border-t border-slate-100 pt-1.5">
                              <div className="font-semibold">{c.evidence_id} · {c.document_title} (p.{c.page_number})</div>
                              <p className="font-mono text-[11px] text-slate-600">{c.exact_passage}</p>
                            </div>
                          ))}
                        </div>
                      </details>
                    )}

                    {activeInv?.dossier?.geospatial && m.role === "assistant" && idx === messages.length - 1 && (
                      <div className="mt-3">
                        <PropertyGeoMap geospatial={activeInv.dossier.geospatial} title={activeInv.title} />
                      </div>
                    )}
                  </div>
                ))}

                {streamingDelta && (
                  <div className="rounded-xl border border-amber-200 bg-white p-4 text-xs">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{streamingDelta}</ReactMarkdown>
                  </div>
                )}
                <div ref={endRef} />
              </div>

              <div className="border-t border-slate-200 p-3 flex items-center gap-2">
                <button
                  onClick={toggleVoiceInput}
                  className={`rounded-lg border p-2 ${listening ? "border-red-600 text-red-700" : "border-slate-300 text-slate-600"}`}
                  aria-label="Voice input"
                >
                  {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </button>
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleSendPrompt()}
                  placeholder="Ask LEGIT AI..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-amber-700 focus:outline-none"
                />
                {streaming ? (
                  <button onClick={() => abortRef.current?.abort()} className="rounded-lg bg-red-700 px-4 py-2 text-xs font-bold text-white">
                    <Square className="h-3.5 w-3.5" />
                  </button>
                ) : (
                  <button onClick={() => handleSendPrompt()} className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-bold text-white">
                    <Send className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </section>
          </div>
        )}

        {/* VIEW 5: SECURITY, PRIVACY, MODEL REGISTRY & GOVT INTEGRATIONS */}
        {activeView === "security" && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-4">
              <div className="flex items-center gap-2 text-amber-800 text-xs font-bold uppercase tracking-widest">
                <Shield className="h-4 w-4" /> Security, Privacy &amp; AI Governance
              </div>
              <div className="grid gap-4 md:grid-cols-2 text-xs">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-1.5">
                  <div className="font-bold text-slate-900 flex items-center gap-1.5"><Lock className="h-4 w-4 text-amber-700" /> Account &amp; Tenant Isolation</div>
                  <p>Authenticated User: <strong>{user.username}</strong> ({user.role_label})</p>
                  <p>Password Hashing: Argon2id · Session Expiry: Idle Timeout + CSRF Token · SQLite Tenant Scoping</p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2">
                  <div className="font-bold text-slate-900">External Cloud LLM Opt-In Policy</div>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(activeConv?.external_ai_consent)}
                      onChange={async (e) => {
                        if (!activeConv) return;
                        setActiveConv(await updateConversation(activeConv.id, { external_ai_consent: e.target.checked }));
                      }}
                    />
                    <span>Permit external cloud LLM APIs when configured (local CPU isolated by default)</span>
                  </label>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-3">
              <div className="flex items-center gap-2 text-amber-800 text-xs font-bold uppercase tracking-widest">
                <Database className="h-4 w-4" /> Versioned Model Registry (Honest Dependency &amp; Metric Audit)
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-100 text-slate-800 border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Model Name</th>
                      <th className="px-3 py-2 font-semibold">Version</th>
                      <th className="px-3 py-2 font-semibold">Val Accuracy / Macro F1</th>
                      <th className="px-3 py-2 font-semibold">Runtime Status</th>
                      <th className="px-3 py-2 font-semibold">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {models.map((m) => (
                      <tr key={m.model_id}>
                        <td className="px-3 py-2 font-semibold text-slate-900">{m.model_name}</td>
                        <td className="px-3 py-2 font-mono">{m.model_version}</td>
                        <td className="px-3 py-2">
                          {m.validation_accuracy !== null
                            ? `${(m.validation_accuracy * 100).toFixed(2)}% / F1 ${m.macro_f1 ?? "-"}`
                            : "Not installed (unbenchmarked)"}
                        </td>
                        <td className="px-3 py-2 font-bold">
                          <span className={m.dependencies_satisfied ? "text-emerald-700" : "text-amber-700"}>
                            {m.runtime_status}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-slate-600">{m.notes}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-3">
              <div className="text-xs font-bold uppercase tracking-widest text-amber-800">
                Official Government Portal Integration Availability (Honest Disclosure)
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-100 text-slate-800 border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Portal</th>
                      <th className="px-3 py-2 font-semibold">Access Mode</th>
                      <th className="px-3 py-2 font-semibold">Status</th>
                      <th className="px-3 py-2 font-semibold">Official URL</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {portals.map((p) => (
                      <tr key={p.portal_id}>
                        <td className="px-3 py-2 font-semibold text-slate-900">{p.portal_name}</td>
                        <td className="px-3 py-2">{p.access_mode}</td>
                        <td className="px-3 py-2 font-medium text-amber-800">{p.verification_status}</td>
                        <td className="px-3 py-2">
                          <a href={p.official_source_url} target="_blank" rel="noreferrer" className="text-amber-800 hover:underline">
                            {p.official_source_url}
                          </a>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

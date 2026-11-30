"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertTriangle,
  Copy,
  Download,
  Edit3,
  FileCheck2,
  FilePlus2,
  LogOut,
  Menu,
  Mic,
  MicOff,
  Moon,
  Plus,
  RefreshCw,
  Search,
  Send,
  Shield,
  Square,
  Sun,
  Trash2,
  UploadCloud,
} from "lucide-react";
import type {
  AnswerMode,
  AuthUser,
  Conversation,
  ConversationMessage,
  InvestigationRecord,
} from "@/lib/types";
import {
  clearAuthSession,
  createConversation,
  createSampleBundleInvestigation,
  createSampleInvestigation,
  deleteConversation,
  deleteInvestigation,
  editAndRegenerateMessage,
  getAuthSession,
  getConversationMessages,
  getInvestigation,
  listConversations,
  listInvestigations,
  logoutAccount,
  streamConversationMessage,
  updateConversation,
  uploadInvestigationFiles,
} from "@/lib/api";
import DossierViewer from "@/components/DossierViewer";
import { ChronologyTimeline, FinancialChart, RiskHeatmapChart } from "@/components/AnalyticsCharts";
import PropertyMap from "@/components/PropertyMap";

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

export default function WorkspacePage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLight, setIsLight] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConv, setActiveConv] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [convSearch, setConvSearch] = useState("");
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameText, setRenameText] = useState("");

  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([]);
  const [activeInv, setActiveInv] = useState<InvestigationRecord | null>(null);
  const [showDossier, setShowDossier] = useState(false);

  const [input, setInput] = useState("");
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
    document.documentElement.classList.toggle("dark", !isLight);
  }, [isLight]);

  useEffect(() => {
    const sess = getAuthSession();
    if (!sess.token || !sess.user) {
      router.replace("/auth");
      return;
    }
    setUser(sess.user);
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
        cur = await createConversation({ title: "New Investigation Chat" });
        setConversations([cur]);
      } else {
        setConversations(convs);
      }
      await selectConversation(cur.id, invs);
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
    } else if ((invList || investigations).length > 0) {
      setActiveInv(null);
    }
  }

  async function handleNewChat() {
    const conv = await createConversation({
      title: "New Investigation Chat",
      answer_mode: activeConv?.answer_mode || "Combined Intelligence Mode",
      language: activeConv?.language || "English",
    });
    const list = await listConversations(convSearch);
    setConversations(list);
    setActiveConv(conv);
    setMessages([]);
    setShowDossier(false);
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
      if (list[0]) {
        await selectConversation(list[0].id);
      } else {
        await handleNewChat();
      }
    }
  }

  async function handleSendPrompt(overrideText?: string) {
    const q = (overrideText ?? input).trim();
    if (!q || !activeConv || streaming) return;
    setStatusError("");

    if (editingMsgId) {
      setStreaming(true);
      try {
        await editAndRegenerateMessage(
          activeConv.id,
          editingMsgId,
          q,
          activeConv.answer_mode,
          activeConv.language
        );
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
        setStatusError(e instanceof Error ? e.message : "Streaming failed");
      }
    } finally {
      setStreaming(false);
      setStreamingDelta("");
      abortRef.current = null;
    }
  }

  async function handleFilesUpload(fileList: FileList | null) {
    if (!fileList || !fileList.length || !activeConv) return;
    setUploading(true);
    setStatusError("");
    try {
      const inv = await uploadInvestigationFiles(
        Array.from(fileList),
        activeConv.language,
        activeConv.id
      );
      setActiveInv(inv);
      setShowDossier(true);
      setInvestigations(await listInvestigations());
      setActiveConv(await updateConversation(activeConv.id, { pinned_investigation_id: inv.investigation_id }));
      await handleSendPrompt(
        `Summarize the investigation and key risks for ${inv.title} (${inv.investigation_id}).`
      );
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Upload & analysis failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSampleDeed() {
    if (!activeConv) return;
    setUploading(true);
    setStatusError("");
    try {
      const inv = await createSampleInvestigation(activeConv.language, activeConv.id);
      setActiveInv(inv);
      setShowDossier(true);
      setInvestigations(await listInvestigations());
      setActiveConv(await updateConversation(activeConv.id, { pinned_investigation_id: inv.investigation_id }));
      await handleSendPrompt(
        `Generate a complete evidence summary and highlight extracted events and missing documents for ${inv.investigation_id}.`
      );
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Sample run failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSampleBundle(kind: "ideal" | "non-ideal") {
    if (!activeConv) return;
    setUploading(true);
    setStatusError("");
    try {
      const inv = await createSampleBundleInvestigation(kind, activeConv.language, activeConv.id);
      setActiveInv(inv);
      setShowDossier(true);
      setInvestigations(await listInvestigations());
      setActiveConv(await updateConversation(activeConv.id, { pinned_investigation_id: inv.investigation_id }));
      const feas = inv.dossier?.feasibility;
      await handleSendPrompt(
        `Summarize the Buy-Feasibility Score (${feas?.buy_score ?? "computed"}/100), extracted coordinates, lake/drain buffer alerts, and key findings for ${inv.investigation_id}.`
      );
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Sample bundle run failed.");
    } finally {
      setUploading(false);
    }
  }

  function toggleVoiceInput() {
    const Win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        start: () => void;
        stop: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        start: () => void;
        stop: () => void;
      };
    };
    const Rec = Win.SpeechRecognition || Win.webkitSpeechRecognition;
    if (!Rec) {
      setStatusError("Voice input is not supported in this browser environment.");
      return;
    }
    if (listening) {
      setListening(false);
      return;
    }
    const rec = new Rec();
    rec.lang = "en-IN";
    rec.onresult = (ev) => {
      const transcript = ev.results?.[0]?.[0]?.transcript || "";
      if (transcript) setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    rec.onend = () => setListening(false);
    setListening(true);
    rec.start();
  }

  function exportAnswerMarkdown(m: ConversationMessage) {
    const blob = new Blob([m.content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `legit_ai_response_${m.id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  if (!user) return null;

  return (
    <div
      className="flex h-screen overflow-hidden bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100"
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragOver(false);
        handleFilesUpload(e.dataTransfer.files);
      }}
    >
      {/* Drag Overlay */}
      {dragOver && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/80 backdrop-blur-sm border-4 border-dashed border-amber-400">
          <div className="text-center space-y-2">
            <UploadCloud className="mx-auto h-12 w-12 text-amber-400" />
            <p className="text-lg font-bold text-white">Drop Property PDF, DOCX, or Image to Analyse</p>
          </div>
        </div>
      )}

      {/* Left Persistent Conversations & Investigations Rail */}
      {sidebarOpen && (
        <aside className="w-72 shrink-0 flex flex-col border-r border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900">
          <div className="p-4 border-b border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <Link href="/" className="font-bold tracking-wider text-amber-600 dark:text-amber-300 text-sm">
                LEGIT AI · PROPERTY-MATE
              </Link>
              <button
                onClick={handleNewChat}
                className="inline-flex items-center gap-1 rounded-lg bg-amber-600 px-2.5 py-1.5 text-xs font-bold text-white hover:bg-amber-700"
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
                placeholder="Search conversations..."
                className="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 pl-8 pr-2.5 py-1.5 text-xs"
              />
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            <p className="px-2 pt-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Conversations
            </p>
            {conversations.map((c) => (
              <div
                key={c.id}
                className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs cursor-pointer ${
                  activeConv?.id === c.id
                    ? "bg-amber-500/15 text-amber-800 dark:text-amber-200 font-semibold"
                    : "hover:bg-slate-100 dark:hover:bg-slate-800/70"
                }`}
                onClick={() => selectConversation(c.id)}
              >
                {renamingId === c.id ? (
                  <input
                    autoFocus
                    value={renameText}
                    onClick={(e) => e.stopPropagation()}
                    onChange={(e) => setRenameText(e.target.value)}
                    onBlur={() => handleRenameSubmit(c.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") handleRenameSubmit(c.id);
                    }}
                    className="w-full rounded border border-amber-500 bg-white dark:bg-navy-950 px-1.5 py-0.5 text-xs"
                  />
                ) : (
                  <span className="truncate flex-1">{c.title}</span>
                )}
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setRenamingId(c.id);
                      setRenameText(c.title);
                    }}
                    aria-label="Rename conversation"
                    className="p-1 hover:text-amber-500"
                  >
                    <Edit3 className="h-3 w-3" />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteConv(c.id);
                    }}
                    aria-label="Delete conversation"
                    className="p-1 hover:text-red-500"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              </div>
            ))}

            <div className="pt-4">
              <div className="flex items-center justify-between px-2 pb-1">
                <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
                  Investigations ({investigations.length})
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => handleSampleBundle("ideal")}
                    disabled={uploading}
                    className="text-[10px] font-bold text-emerald-400 hover:underline"
                    title="Run 3-document Ideal Approved Property Bundle"
                  >
                    + Ideal
                  </button>
                  <button
                    onClick={() => handleSampleBundle("non-ideal")}
                    disabled={uploading}
                    className="text-[10px] font-bold text-red-400 hover:underline"
                    title="Run 3-document Non-Ideal Risky Property Bundle"
                  >
                    + Risky
                  </button>
                  <button
                    onClick={handleSampleDeed}
                    disabled={uploading}
                    className="text-[10px] font-bold text-amber-300 hover:underline"
                  >
                    + Deed
                  </button>
                </div>
              </div>
              {investigations.map((inv) => (
                <div
                  key={inv.investigation_id}
                  onClick={async () => {
                    const full = await getInvestigation(inv.investigation_id);
                    setActiveInv(full);
                    setShowDossier(true);
                    if (activeConv) {
                      await updateConversation(activeConv.id, {
                        pinned_investigation_id: inv.investigation_id,
                      });
                    }
                  }}
                  className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs cursor-pointer ${
                    activeInv?.investigation_id === inv.investigation_id
                      ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 font-semibold"
                      : "hover:bg-slate-100 dark:hover:bg-slate-800/70"
                  }`}
                >
                  <div className="truncate flex-1">
                    <div className="truncate">{inv.title}</div>
                    <div className="text-[10px] opacity-70">{inv.investigation_id}</div>
                  </div>
                  <button
                    onClick={async (e) => {
                      e.stopPropagation();
                      await deleteInvestigation(inv.investigation_id);
                      if (activeInv?.investigation_id === inv.investigation_id) {
                        setActiveInv(null);
                        setShowDossier(false);
                      }
                      setInvestigations(await listInvestigations());
                    }}
                    aria-label="Delete investigation"
                    className="opacity-0 group-hover:opacity-100 p-1 hover:text-red-500"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="p-3 border-t border-slate-200 dark:border-slate-800 text-xs space-y-2">
            <label className="flex items-center justify-between text-[11px] text-slate-600 dark:text-slate-300">
              <span>Allow Cloud AI</span>
              <input
                type="checkbox"
                checked={Boolean(activeConv?.external_ai_consent)}
                onChange={async (e) => {
                  if (!activeConv) return;
                  const upd = await updateConversation(activeConv.id, {
                    external_ai_consent: e.target.checked,
                  });
                  setActiveConv(upd);
                }}
              />
            </label>
            <div className="flex items-center justify-between">
              <div className="truncate">
                <div className="font-bold">{user.full_name}</div>
                <div className="text-[10px] text-slate-500">{user.role_label}</div>
              </div>
              <button
                onClick={async () => {
                  await logoutAccount();
                  router.replace("/auth");
                }}
                className="rounded-lg border border-slate-300 dark:border-slate-700 p-1.5 hover:text-red-500"
                title="Sign out & clear temporary files"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </aside>
      )}

      {/* Main Conversational & Intelligence Canvas */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Top Controls Header */}
        <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-amber-500/20 bg-white/90 dark:bg-navy-900/90 px-4 py-2.5">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setSidebarOpen((v) => !v)}
              className="rounded-lg border border-slate-200 dark:border-slate-700 p-1.5"
              aria-label="Toggle sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
            <select
              value={activeConv?.answer_mode || "Combined Intelligence Mode"}
              onChange={async (e) => {
                if (!activeConv) return;
                const upd = await updateConversation(activeConv.id, {
                  answer_mode: e.target.value as AnswerMode,
                });
                setActiveConv(upd);
              }}
              aria-label="Answer mode"
              className="rounded-lg border border-amber-500/35 bg-amber-500/10 px-2.5 py-1 text-xs font-bold text-amber-800 dark:text-amber-200"
            >
              {ALL_MODES.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <select
              value={activeConv?.language || "English"}
              onChange={async (e) => {
                if (!activeConv) return;
                const upd = await updateConversation(activeConv.id, { language: e.target.value });
                setActiveConv(upd);
              }}
              aria-label="Output language"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-2.5 py-1 text-xs font-semibold"
            >
              {ALL_LANGS.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="hidden sm:inline-flex items-center gap-1 rounded-full border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-[11px]">
              <Shield className="h-3 w-3 text-emerald-500" />
              {activeConv?.external_ai_consent ? "Cloud Permitted" : "Local Isolated"}
            </span>
            {activeInv && (
              <button
                onClick={() => setShowDossier((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-bold text-white"
              >
                <FileCheck2 className="h-3.5 w-3.5" />
                {showDossier ? "Hide 7-Section Dossier & Map" : "Open 7-Section Dossier & Map"}
              </button>
            )}
            <button
              onClick={() => setIsLight((v) => !v)}
              className="rounded-lg border border-slate-200 dark:border-slate-700 p-1.5"
              aria-label="Toggle theme"
            >
              {isLight ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
          </div>
        </header>

        {/* Conversation Body + Optional Inline 27-Section Dossier */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-5">
          {showDossier && activeInv && (
            <DossierViewer investigation={activeInv} onClose={() => setShowDossier(false)} />
          )}

          {messages.length === 0 && !streamingDelta && (
            <div className="mx-auto max-w-2xl text-center py-10 space-y-4">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-amber-200">
                LEGIT AI Investigation Workspace
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Upload PDFs, DOCX, or scanned deeds here — or ask any general, statutory, or financial question.
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                <button
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950"
                >
                  <UploadCloud className="h-4 w-4" /> Upload Property Documents
                </button>
                <button
                  onClick={() => handleSampleBundle("ideal")}
                  disabled={uploading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/45 bg-emerald-500/10 px-4 py-2 text-xs font-bold text-emerald-200"
                >
                  <FilePlus2 className="h-4 w-4" /> Ideal Property Bundle
                </button>
                <button
                  onClick={() => handleSampleBundle("non-ideal")}
                  disabled={uploading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-red-500/45 bg-red-500/10 px-4 py-2 text-xs font-bold text-red-200"
                >
                  <AlertTriangle className="h-4 w-4" /> Non-Ideal Risk Bundle
                </button>
                <button
                  onClick={handleSampleDeed}
                  disabled={uploading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/35 px-4 py-2 text-xs font-bold text-amber-200"
                >
                  <FilePlus2 className="h-4 w-4" /> Sample Sale Deed
                </button>
              </div>
            </div>
          )}

          {messages.map((m, idx) => (
            <div
              key={m.id}
              className={`mx-auto max-w-4xl rounded-2xl border p-4 sm:p-5 ${
                m.role === "user"
                  ? "border-amber-500/30 bg-amber-500/10"
                  : "border-slate-200 dark:border-slate-800 bg-white dark:bg-navy-900/90"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 pb-2 mb-2 border-b border-slate-200/70 dark:border-slate-800 text-[11px]">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold uppercase tracking-wider text-amber-700 dark:text-amber-300">
                    {m.role === "user" ? user.full_name : "LEGIT AI"}
                  </span>
                  {m.answer_mode && (
                    <span className="rounded-full bg-slate-100 dark:bg-navy-950 px-2 py-0.5 text-[10px]">
                      {m.answer_mode}
                    </span>
                  )}
                  {m.role === "assistant" && (
                    <span className="text-slate-500 dark:text-slate-400">
                      Confidence: <strong>{Math.round((m.confidence || 0) * 100)}%</strong> · Coverage:{" "}
                      <strong>{Math.round((m.evidence_coverage || 0) * 100)}%</strong>
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  {m.role === "user" ? (
                    <button
                      onClick={() => {
                        setEditingMsgId(m.id);
                        setInput(m.content);
                      }}
                      className="inline-flex items-center gap-1 rounded px-2 py-0.5 hover:bg-slate-200 dark:hover:bg-slate-800"
                    >
                      <Edit3 className="h-3 w-3" /> Edit
                    </button>
                  ) : (
                    <>
                      <button
                        onClick={() => {
                          navigator.clipboard?.writeText(m.content);
                          setCopiedId(m.id);
                          setTimeout(() => setCopiedId(null), 1500);
                        }}
                        className="inline-flex items-center gap-1 rounded px-2 py-0.5 hover:bg-slate-200 dark:hover:bg-slate-800"
                      >
                        <Copy className="h-3 w-3" /> {copiedId === m.id ? "Copied" : "Copy"}
                      </button>
                      <button
                        onClick={() => exportAnswerMarkdown(m)}
                        className="inline-flex items-center gap-1 rounded px-2 py-0.5 hover:bg-slate-200 dark:hover:bg-slate-800"
                      >
                        <Download className="h-3 w-3" /> Export
                      </button>
                      {idx > 0 && messages[idx - 1]?.role === "user" && (
                        <button
                          onClick={() => handleSendPrompt(messages[idx - 1].content)}
                          className="inline-flex items-center gap-1 rounded px-2 py-0.5 hover:bg-slate-200 dark:hover:bg-slate-800"
                        >
                          <RefreshCw className="h-3 w-3" /> Regenerate
                        </button>
                      )}
                    </>
                  )}
                </div>
              </div>

              <div className="prose prose-sm dark:prose-invert max-w-none legal-prose">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
              </div>

              {m.warnings?.length > 0 && (
                <div className="mt-3 space-y-1.5">
                  {m.warnings.map((w, wi) => (
                    <div
                      key={wi}
                      className="flex items-start gap-2 rounded-lg border border-amber-500/35 bg-amber-500/10 px-3 py-2 text-xs text-amber-800 dark:text-amber-200"
                    >
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>
              )}

              {m.citations?.length > 0 && (
                <details className="mt-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950/70 p-3 text-xs">
                  <summary className="cursor-pointer font-bold text-amber-700 dark:text-amber-300">
                    Evidence Citations ({m.citations.length} source passages)
                  </summary>
                  <div className="mt-2 space-y-2">
                    {m.citations.map((c, ci) => (
                      <div key={ci} className="border-t border-slate-200 dark:border-slate-800 pt-2">
                        <div className="font-semibold">
                          {c.evidence_id} · {c.document_title} (Page {c.page_number})
                        </div>
                        <p className="mt-1 font-mono text-[11px] opacity-85">{c.exact_passage}</p>
                      </div>
                    ))}
                  </div>
                </details>
              )}

              {activeInv?.dossier?.feasibility && (
                <div className="mt-4">
                  <PropertyMap
                    feasibility={activeInv.dossier.feasibility}
                    title={activeInv.title}
                  />
                </div>
              )}

              {m.visual_payload?.risk_heatmap && m.visual_payload.risk_heatmap.length > 0 && (
                <div className="mt-4">
                  <RiskHeatmapChart items={m.visual_payload.risk_heatmap} />
                </div>
              )}

              {m.visual_payload?.chronology_timeline && m.visual_payload.chronology_timeline.length > 0 && (
                <div className="mt-4">
                  <ChronologyTimeline events={m.visual_payload.chronology_timeline} />
                </div>
              )}

              {m.visual_payload?.financial_breakdown && (
                <div className="mt-4">
                  <FinancialChart
                    title={m.visual_payload.financial_breakdown.title}
                    series={m.visual_payload.financial_breakdown.series}
                  />
                </div>
              )}

              {m.follow_ups?.length > 0 && idx === messages.length - 1 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {m.follow_ups.map((fup, fi) => (
                    <button
                      key={fi}
                      onClick={() => handleSendPrompt(fup)}
                      className="rounded-lg border border-slate-200 dark:border-amber-500/25 bg-slate-50 dark:bg-navy-950 px-3 py-1 text-xs hover:border-amber-500"
                    >
                      {fup}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}

          {streamingDelta && (
            <div className="mx-auto max-w-4xl rounded-2xl border border-amber-500/30 bg-white dark:bg-navy-900 p-4 text-sm legal-prose">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{streamingDelta}</ReactMarkdown>
            </div>
          )}

          {statusError && (
            <div className="mx-auto max-w-4xl rounded-xl border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-300">
              {statusError}
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Prompt Input Dock */}
        <div className="border-t border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-900 px-4 py-3">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendPrompt();
            }}
            className="mx-auto max-w-4xl flex items-center gap-2"
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".pdf,.docx,.jpg,.jpeg,.png,.tif,.tiff"
              className="hidden"
              onChange={(e) => handleFilesUpload(e.target.files)}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              title="Attach property documents (PDF, DOCX, Images)"
              className="rounded-xl border border-slate-300 dark:border-slate-700 p-2.5 hover:border-amber-500"
            >
              <UploadCloud className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={toggleVoiceInput}
              title="Voice input"
              className={`rounded-xl border p-2.5 ${
                listening
                  ? "border-red-500 text-red-500"
                  : "border-slate-300 dark:border-slate-700"
              }`}
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                editingMsgId
                  ? "Editing prompt — press Send to regenerate from this turn..."
                  : "Ask LEGIT AI or drop property documents anywhere..."
              }
              className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-4 py-2.5 text-sm"
            />
            {streaming ? (
              <button
                type="button"
                onClick={() => abortRef.current?.abort()}
                className="inline-flex items-center gap-1 rounded-xl bg-red-600 px-4 py-2.5 text-xs font-bold text-white"
              >
                <Square className="h-3.5 w-3.5" /> Stop
              </button>
            ) : (
              <button
                type="submit"
                disabled={uploading}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-600 px-4 py-2.5 text-xs font-bold text-white hover:bg-amber-700"
              >
                <Send className="h-3.5 w-3.5" /> {uploading ? "Analysing..." : "Send"}
              </button>
            )}
          </form>
        </div>
      </main>
    </div>
  );
}

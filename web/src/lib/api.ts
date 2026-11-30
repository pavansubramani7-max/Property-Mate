import type {
  AnswerMode,
  AuthUser,
  Conversation,
  ConversationMessage,
  GovernmentPortalRecord,
  InvestigationJob,
  InvestigationRecord,
  LegitQueryResult,
  ModelRegistryItem,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8010";

const TOKEN_KEY = "legit_ai_access_token";
const CSRF_KEY = "legit_ai_csrf_token";
const USER_KEY = "legit_ai_user";

export function saveAuthSession(token: string, csrf: string, user: AuthUser) {
  if (typeof window === "undefined") return;
  sessionStorage.setItem(TOKEN_KEY, token);
  sessionStorage.setItem(CSRF_KEY, csrf);
  sessionStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function getAuthSession(): {
  token: string | null;
  csrf: string | null;
  user: AuthUser | null;
} {
  if (typeof window === "undefined") {
    return { token: null, csrf: null, user: null };
  }
  const token = sessionStorage.getItem(TOKEN_KEY);
  const csrf = sessionStorage.getItem(CSRF_KEY);
  const rawUser = sessionStorage.getItem(USER_KEY);
  let user: AuthUser | null = null;
  try {
    user = rawUser ? (JSON.parse(rawUser) as AuthUser) : null;
  } catch {
    user = null;
  }
  return { token, csrf, user };
}

export function clearAuthSession() {
  if (typeof window === "undefined") return;
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(CSRF_KEY);
  sessionStorage.removeItem(USER_KEY);
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { token, csrf } = getAuthSession();
  const headers = new Headers(init.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (csrf) headers.set("X-CSRF-Token", csrf);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail ? (Array.isArray(data.detail) ? data.detail.join("; ") : String(data.detail)) : msg;
    } catch {
      /* ignore parse error */
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export async function getCapabilities() {
  return apiFetch<{
    central_ai: string;
    product: string;
    answer_modes: AnswerMode[];
    supported_languages: string[];
    provider_status: {
      active_provider: string;
      cloud_configured: boolean;
      ollama_configured: boolean;
      available_providers: string[];
      disclosure: string;
    };
    calibrated_models: Record<string, number | boolean>;
  }>("/api/v1/legit/capabilities");
}

export async function streamPublicAsk(
  question: string,
  answerMode: AnswerMode,
  preferredLanguage: string,
  onToken: (delta: string) => void,
  signal?: AbortSignal
): Promise<LegitQueryResult> {
  const res = await fetch(`${API_BASE}/api/v1/legit/public-ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      answer_mode: answerMode,
      preferred_language: preferredLanguage,
    }),
    signal,
  });
  if (!res.ok || !res.body) {
    throw new Error(`Request failed (${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  let finalPayload: LegitQueryResult | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split("\n\n");
    buf = lines.pop() || "";
    for (const chunk of lines) {
      const line = chunk.trim();
      if (!line.startsWith("data:")) continue;
      const evt = JSON.parse(line.slice(5).trim());
      if (evt.type === "token" && evt.delta) {
        onToken(evt.delta);
      } else if (evt.type === "complete" && evt.payload) {
        finalPayload = evt.payload as LegitQueryResult;
      }
    }
  }
  if (!finalPayload) throw new Error("Stream ended without completion payload.");
  return finalPayload;
}

export async function loginAccount(username: string, password: string) {
  const res = await apiFetch<{
    access_token: string;
    csrf_token: string;
    expires_at: number;
    user: AuthUser;
  }>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  saveAuthSession(res.access_token, res.csrf_token, res.user);
  return res.user;
}

export async function registerAccount(payload: {
  username: string;
  full_name: string;
  password: string;
  role: string;
  organisation: string;
}) {
  return apiFetch("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function recoverPassword(payload: {
  username: string;
  full_name: string;
  new_password: string;
}) {
  return apiFetch<{ ok: boolean; message: string }>("/api/v1/auth/recover", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function logoutAccount() {
  try {
    await apiFetch("/api/v1/auth/logout", { method: "POST" });
  } finally {
    clearAuthSession();
  }
}

export async function listConversations(search = "") {
  const qs = search ? `?search=${encodeURIComponent(search)}` : "";
  const data = await apiFetch<{ conversations: Conversation[] }>(`/api/v1/conversations${qs}`);
  return data.conversations;
}

export async function createConversation(payload: {
  title?: string;
  answer_mode?: AnswerMode;
  language?: string;
  external_ai_consent?: boolean;
}) {
  const data = await apiFetch<{ conversation: Conversation }>("/api/v1/conversations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return data.conversation;
}

export async function updateConversation(
  convId: string,
  payload: Partial<{
    title: string;
    answer_mode: AnswerMode;
    language: string;
    external_ai_consent: boolean;
    pinned_investigation_id: string;
    retention_days: number;
  }>
) {
  const data = await apiFetch<{ conversation: Conversation }>(`/api/v1/conversations/${convId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
  return data.conversation;
}

export async function deleteConversation(convId: string) {
  return apiFetch<{ ok: boolean }>(`/api/v1/conversations/${convId}`, { method: "DELETE" });
}

export async function getConversationMessages(convId: string) {
  return apiFetch<{ conversation: Conversation; messages: ConversationMessage[] }>(
    `/api/v1/conversations/${convId}/messages`
  );
}

export async function streamConversationMessage(
  convId: string,
  payload: {
    question: string;
    answer_mode?: AnswerMode;
    preferred_language?: string;
    investigation_id?: string;
    external_ai_consent?: boolean;
  },
  onToken: (delta: string) => void,
  signal?: AbortSignal
): Promise<{ assistant_message: ConversationMessage; payload: LegitQueryResult }> {
  const { token, csrf } = getAuthSession();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (csrf) headers["X-CSRF-Token"] = csrf;

  const res = await fetch(`${API_BASE}/api/v1/conversations/${convId}/stream`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok || !res.body) {
    throw new Error(`Chat stream failed (${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  let doneData: { assistant_message: ConversationMessage; payload: LegitQueryResult } | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const events = buf.split("\n\n");
    buf = events.pop() || "";
    for (const chunk of events) {
      const line = chunk.trim();
      if (!line.startsWith("data:")) continue;
      const evt = JSON.parse(line.slice(5).trim());
      if (evt.type === "token" && evt.delta) onToken(evt.delta);
      if (evt.type === "complete") {
        doneData = { assistant_message: evt.assistant_message, payload: evt.payload };
      }
    }
  }
  if (!doneData) throw new Error("Stream ended unexpectedly.");
  return doneData;
}

export async function editAndRegenerateMessage(
  convId: string,
  msgId: string,
  question: string,
  answer_mode?: AnswerMode,
  preferred_language?: string
) {
  return apiFetch<{ user_message: ConversationMessage; assistant_message: ConversationMessage; result: LegitQueryResult }>(
    `/api/v1/conversations/${convId}/messages/${msgId}`,
    {
      method: "PUT",
      body: JSON.stringify({ question, answer_mode, preferred_language }),
    }
  );
}

export async function listInvestigations() {
  const data = await apiFetch<{ investigations: InvestigationRecord[] }>("/api/v1/investigations");
  return data.investigations;
}

export async function getInvestigation(invId: string) {
  const data = await apiFetch<{ investigation: InvestigationRecord }>(`/api/v1/investigations/${invId}`);
  return data.investigation;
}

export async function createSampleInvestigation(preferredLanguage: string, conversationId?: string) {
  const qs = new URLSearchParams({ preferred_language: preferredLanguage });
  if (conversationId) qs.set("conversation_id", conversationId);
  const data = await apiFetch<{ investigation: InvestigationRecord }>(
    `/api/v1/investigations/sample?${qs.toString()}`,
    { method: "POST" }
  );
  return data.investigation;
}

export async function createSyntheticCaseInvestigation(
  caseName: "green_meadows" | "lakeview_enclave",
  preferredLanguage: string,
  conversationId?: string
) {
  const qs = new URLSearchParams({ preferred_language: preferredLanguage });
  if (conversationId) qs.set("conversation_id", conversationId);
  const data = await apiFetch<{ investigation: InvestigationRecord }>(
    `/api/v1/cases/${caseName}?${qs.toString()}`,
    { method: "POST" }
  );
  return data.investigation;
}

export async function submitInvestigationJob(
  files: File[],
  preferredLanguage: string,
  conversationId?: string,
  overrideLat?: number,
  overrideLon?: number
) {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  fd.append("preferred_language", preferredLanguage);
  if (conversationId) fd.append("conversation_id", conversationId);
  if (overrideLat !== undefined) fd.append("override_lat", String(overrideLat));
  if (overrideLon !== undefined) fd.append("override_lon", String(overrideLon));
  const data = await apiFetch<{ job: InvestigationJob }>("/api/v1/jobs/investigate", {
    method: "POST",
    body: fd,
  });
  return data.job;
}

export async function getJobStatus(jobId: string) {
  const data = await apiFetch<{ job: InvestigationJob }>(`/api/v1/jobs/${jobId}`);
  return data.job;
}

export async function getModelRegistry() {
  const data = await apiFetch<{ models: ModelRegistryItem[] }>("/api/v1/models/registry");
  return data.models;
}

export async function getGeospatialIntegrations() {
  const data = await apiFetch<{ integrations: GovernmentPortalRecord[] }>("/api/v1/geospatial/integrations");
  return data.integrations;
}

export async function uploadInvestigationFiles(
  files: File[],
  preferredLanguage: string,
  conversationId?: string
) {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  fd.append("preferred_language", preferredLanguage);
  if (conversationId) fd.append("conversation_id", conversationId);
  const data = await apiFetch<{ investigation: InvestigationRecord }>("/api/v1/investigations/upload", {
    method: "POST",
    body: fd,
  });
  return data.investigation;
}

export async function deleteInvestigation(invId: string) {
  return apiFetch<{ ok: boolean }>(`/api/v1/investigations/${invId}`, { method: "DELETE" });
}

export async function downloadInvestigationExport(invId: string, fmt: "pdf" | "xlsx" | "html" | "json" | "csv") {
  const { token } = getAuthSession();
  const res = await fetch(`${API_BASE}/api/v1/investigations/${invId}/export/${fmt}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    let msg = `Export failed (${res.status})`;
    try {
      const d = await res.json();
      msg = d.detail || msg;
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `legit_ai_dossier_${invId}.${fmt}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

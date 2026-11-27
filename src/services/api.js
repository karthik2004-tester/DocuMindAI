import { getAccessToken } from "./supabase";

const configuredApiBase = import.meta.env.VITE_API_BASE_URL?.trim();
const isLocalPreview =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1");

const API_BASE =
  configuredApiBase ||
  (isLocalPreview ? "http://127.0.0.1:8000" : "");

async function request(path, options = {}) {
  const headers = new Headers(options.headers);
  const accessToken = await getAccessToken();
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const type = response.headers.get("content-type") || "";
  const data = type.includes("application/json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    const detail = typeof data === "object" && data !== null ? data.detail : data;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg || JSON.stringify(item)).join("; ")
      : detail;
    throw new Error(message || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  getCurrentUser: () => request("/api/auth/me"),
  getHealth: () => request("/health"),
  getOverview: () => request("/api/overview"),
  getDocuments: () => request("/api/documents"),
  uploadDocument: (file, category = "General") => {
    const form = new FormData();
    form.append("file", file);
    form.append("category", category);
    return request("/api/documents", { method: "POST", body: form });
  },
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: "DELETE" }),
  ask: (question, top_k = 5, document_ids = null) =>
    request("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        top_k,
        ...(document_ids && document_ids.length ? { document_ids } : {}),
      }),
    }),
  compare: (document_ids, question) =>
    request("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_ids, question }),
    }),
  getInsights: () => request("/api/insights"),
  saveInsight: (insight) =>
    request("/api/insights", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(insight),
    }),
  deleteInsight: (id) => request(`/api/insights/${id}`, { method: "DELETE" }),
  getActivity: () => request("/api/activity"),
};

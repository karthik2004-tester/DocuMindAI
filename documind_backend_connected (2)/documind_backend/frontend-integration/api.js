// Copy to frontend/src/services/api.js
// In frontend .env set VITE_API_BASE_URL=http://127.0.0.1:8000

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const type = response.headers.get("content-type") || "";
  const data = type.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof data === "object" ? data.detail : data;
    throw new Error(message || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  getOverview: () => request("/api/overview"),
  getDocuments: () => request("/api/documents"),
  uploadDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/documents", { method: "POST", body: form });
  },
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: "DELETE" }),
  ask: (question, top_k = 5) => request("/api/ask", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k }),
  }),
  compare: (document_ids, question) => request("/api/compare", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_ids, question }),
  }),
  getInsights: () => request("/api/insights"),
  saveInsight: (insight) => request("/api/insights", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(insight),
  }),
  deleteInsight: (id) => request(`/api/insights/${id}`, { method: "DELETE" }),
  getActivity: () => request("/api/activity"),
};

const API_BASE_URL =
  process.env.REACT_APP_API_URL?.replace(/\/+$/, "") || "http://127.0.0.1:8011";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const isJson = response.headers.get("content-type")?.includes("application/json");
  const data = isJson ? await response.json() : null;

  if (!response.ok) {
    const message =
      data?.detail || `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return data;
}

export function fetchHealth() {
  return request("/api/health");
}

export function fetchFAQs({ category = "", search = "" } = {}) {
  const params = new URLSearchParams();
  if (category && category !== "All") {
    params.set("category", category);
  }
  if (search.trim()) {
    params.set("search", search.trim());
  }
  const qs = params.toString();
  return request(`/api/faqs${qs ? `?${qs}` : ""}`);
}

export function fetchCategories() {
  return request("/api/faqs/categories");
}

export function fetchSuggestedQuestions(limit = 6) {
  return request(`/api/faqs/suggested?limit=${limit}`);
}

export function sendChatMessage({ message, sessionId = null }) {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      session_id: sessionId,
    }),
  });
}

export function fetchChatSessions() {
  return request("/api/chat/sessions");
}

export function fetchChatHistory(sessionId) {
  return request(`/api/chat/history/${encodeURIComponent(sessionId)}`);
}

export function deleteChatSession(sessionId) {
  return request(`/api/chat/history/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}

export function clearAllChatHistory() {
  return request("/api/chat/history", {
    method: "DELETE",
  });
}

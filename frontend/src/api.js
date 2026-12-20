const configuredBase = import.meta.env.VITE_API_URL;
const BASE =
  configuredBase ||
  (["localhost", "127.0.0.1"].includes(window.location.hostname)
    ? "http://localhost:8000"
    : "");

export function getToken() {
  return localStorage.getItem("token");
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(BASE + path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
    if (res.status === 401 && !path.startsWith("/auth/")) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.dispatchEvent(new Event("auth:expired"));
    }
    throw new Error(detail || "Something went wrong");
  }
  return data;
}

export const api = {
  register: (body) => request("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => request("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  roles: () => request("/roles"),
  startSession: (role, num_questions) =>
    request("/sessions", { method: "POST", body: JSON.stringify({ role, num_questions }) }),
  submitAnswer: (sid, body) =>
    request(`/sessions/${sid}/answers`, { method: "POST", body: JSON.stringify(body) }),
  finish: (sid) => request(`/sessions/${sid}/finish`, { method: "POST" }),
  history: () => request("/sessions"),
  session: (sid) => request(`/sessions/${sid}`),
  stats: () => request("/stats"),
};

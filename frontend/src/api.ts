export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
}
export interface TokenResponse {
  access_token: string; // returned for API tools; the browser ignores it: the session lives in an HttpOnly cookie
  token_type: string;
  user: User;
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

function apiUrl(path: string): string {
  return `${API_BASE_URL}/api${path}`;
}

async function fetchWithTimeout(input: string, init: RequestInit = {}, timeoutMs = 45000): Promise<Response> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("The request timed out. Check your connection and try again.");
    }
    throw new Error("Unable to reach the CYBERQUENCE API. Check your connection and try again.");
  } finally {
    window.clearTimeout(timeout);
  }
}

/** The CSRF token is a readable cookie that we echo back in a header on every state-changing request. */
function csrfToken(): string {
  const m = document.cookie.split("; ").find((c) => c.startsWith("cq_csrf="));
  return m ? decodeURIComponent(m.split("=")[1]) : "";
}

async function parse<T>(res: Response): Promise<T> {
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = body.detail;
    const msg = Array.isArray(detail) ? detail.map((d: { msg: string }) => d.msg).join("; ") : detail;
    throw new Error(msg || `Request failed (${res.status})`);
  }
  return body as T;
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", "X-CSRF-Token": csrfToken() };
  const res = await fetchWithTimeout(apiUrl(path), { credentials: "include", ...options, headers: { ...headers, ...(options.headers as object) } });
  return parse<T>(res);
}

export async function upload<T>(path: string, file: File): Promise<T> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetchWithTimeout(apiUrl(path), { method: "POST", body: form, credentials: "include", headers: { "X-CSRF-Token": csrfToken() } });
  return parse<T>(res);
}

/** Download a JSON response as a file (used for the privacy export). */
export async function download(path: string, filename: string): Promise<void> {
  const res = await fetch(`/api${path}`, { credentials: "same-origin" });
  if (!res.ok) throw new Error(`Download failed (${res.status})`);
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

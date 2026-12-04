// Browser API client. All calls go to the same origin (/api is proxied to
// the backend), so cookies are first-party. Unsafe methods carry the CSRF
// token read from the non-httpOnly `qubico_csrf` cookie.

export const API = "/api/v1";
const CSRF_COOKIE = "qubico_csrf";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
    public requestId?: string,
  ) {
    super(message);
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.split("; ").find((c) => c.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null;
}

let csrfPromise: Promise<string> | null = null;

async function csrfToken(): Promise<string> {
  const existing = readCookie(CSRF_COOKIE);
  if (existing) return existing;
  csrfPromise ??= fetch(`${API}/auth/csrf`, { credentials: "same-origin" })
    .then((r) => r.json())
    .then((body: { csrf_token: string }) => body.csrf_token)
    .finally(() => {
      csrfPromise = null;
    });
  return csrfPromise;
}

type Options = { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal };

export async function api<T>(path: string, { method = "GET", body, form, signal }: Options = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET" && method !== "HEAD") headers["X-CSRF-Token"] = await csrfToken();
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(`${API}${path}`, {
      method,
      headers,
      body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
      credentials: "same-origin",
      signal,
    });
  } catch (err) {
    if ((err as Error).name === "AbortError") throw err;
    throw new ApiError(0, "network", "Network error");
  }
  if (response.status === 204) return null as T;
  const text = await response.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  if (!response.ok) {
    const err = (data as { error?: { code?: string; message?: string; details?: Record<string, unknown>; request_id?: string } })?.error;
    throw new ApiError(
      response.status,
      err?.code ?? (response.status >= 500 ? "unknown" : `http_${response.status}`),
      err?.message ?? response.statusText,
      err?.details ?? {},
      err?.request_id,
    );
  }
  return data as T;
}

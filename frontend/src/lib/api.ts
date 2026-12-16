const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export function getStoredToken(): string | null {
  return localStorage.getItem("kalai_access_token");
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem("kalai_access_token", access);
  localStorage.setItem("kalai_refresh_token", refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem("kalai_access_token");
  localStorage.removeItem("kalai_refresh_token");
}

/** Error with the HTTP status so callers can react (e.g. 401 -> sign in again). */
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

const SERVER_DOWN =
  "Cannot reach the KALAI server. Please make sure the backend is running (see README: start-backend) and try again.";

/** FastAPI returns `detail` as a string, or as a list of validation errors for 422. */
function readableDetail(body: any, status: number): string {
  const d = body?.detail ?? body?.message;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    return d
      .map((e: any) => {
        const field = Array.isArray(e?.loc) ? e.loc.filter((x: any) => x !== "body").join(" → ") : "";
        return field ? `${field}: ${e?.msg}` : e?.msg;
      })
      .filter(Boolean)
      .join("; ");
  }
  if (status === 401) return "Your session has ended. Please sign in again.";
  if (status === 403) return "You do not have permission to do that.";
  if (status === 429) return "Too many attempts. Please wait a minute and try again.";
  if (status >= 500) return SERVER_DOWN;
  return `Request failed (${status})`;
}

let refreshInFlight: Promise<boolean> | null = null;

/** Exchange the refresh token for a new access token (one shared attempt for concurrent calls). */
async function tryRefresh(): Promise<boolean> {
  const refresh = localStorage.getItem("kalai_refresh_token");
  if (!refresh) return false;
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refresh }),
        });
        if (!res.ok) return false;
        const data = await res.json();
        if (!data.access_token) return false;
        localStorage.setItem("kalai_access_token", data.access_token);
        if (data.refresh_token) localStorage.setItem("kalai_refresh_token", data.refresh_token);
        return true;
      } catch {
        return false;
      } finally {
        setTimeout(() => (refreshInFlight = null), 0);
      }
    })();
  }
  return refreshInFlight;
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}, _retried = false): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...((options.headers as Record<string, string>) || {}),
  };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(SERVER_DOWN, 0);
  }

  // Expired access token: refresh once and retry (never for the auth endpoints themselves).
  if (res.status === 401 && token && !_retried && !path.startsWith("/api/auth/login") && !path.startsWith("/api/auth/refresh")) {
    if (await tryRefresh()) return apiFetch<T>(path, options, true);
    clearStoredTokens();
    window.dispatchEvent(new CustomEvent("kalai:session-expired"));
  }

  if (!res.ok) {
    let body: any = null;
    try {
      body = await res.json();
    } catch {
      // Empty/non-JSON body: typically the dev proxy reporting that the backend is unreachable.
    }
    throw new ApiError(readableDetail(body, res.status), res.status);
  }

  if (res.status === 204) return {} as T;
  return res.json();
}

export async function uploadFile(file: File, subfolder = "general", imagesOnly = false) {
  const form = new FormData();
  form.append("file", file);
  form.append("subfolder", subfolder);
  form.append("images_only", String(imagesOnly));
  return apiFetch<{ url: string; filename: string }>("/api/uploads", {
    method: "POST",
    body: form,
  });
}

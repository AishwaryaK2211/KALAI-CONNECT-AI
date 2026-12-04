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

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || err.message || msg;
    } catch {
      // ignore non-json
    }
    throw new Error(msg);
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

import React, { createContext, useContext, useEffect, useState } from "react";
import { ApiError, apiFetch, clearStoredTokens, getStoredToken, setStoredTokens } from "../lib/api";
import { AppLanguage, SUPPORTED_LANGUAGES, translateKey } from "../i18n/translations";

export type UserRole = "artisan" | "buyer" | "cooperative" | "admin";
export type { AppLanguage };

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  phone?: string;
  preferred_language: string;
  artisan_profile?: any;
  buyer_profile?: any;
  cooperative_profile?: any;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  lang: AppLanguage;
  setLang: (l: AppLanguage) => Promise<void>;
  login: (email: string, password: string) => Promise<AuthUser>;
  register: (payload: Record<string, any>) => Promise<AuthUser>;
  logout: () => void;
  refreshMe: () => Promise<void>;
  t: (en: string, taOrKey?: string) => string;
  tk: (key: string, fallback?: string) => string;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const VALID_CODES = new Set(SUPPORTED_LANGUAGES.map((l) => l.code));

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [lang, setLangState] = useState<AppLanguage>(() => {
    const saved = localStorage.getItem("kalai_lang") as AppLanguage;
    return VALID_CODES.has(saved) ? saved : "en";
  });

  const refreshMe = async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<AuthUser>("/api/auth/me");
      setUser(me);
      const saved = localStorage.getItem("kalai_lang") as AppLanguage;
      if (!saved && VALID_CODES.has(me.preferred_language as AppLanguage)) {
        setLangState(me.preferred_language as AppLanguage);
      }
    } catch (err) {
      // Only an authentication failure ends the session; a temporarily unreachable server must not log the user out.
      if (err instanceof ApiError && (err.status === 401 || err.status === 403)) clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshMe();
    const onExpired = () => setUser(null);
    window.addEventListener("kalai:session-expired", onExpired);
    return () => window.removeEventListener("kalai:session-expired", onExpired);
  }, []);

  const setLang = async (next: AppLanguage) => {
    setLangState(next);
    localStorage.setItem("kalai_lang", next);
    const meta = SUPPORTED_LANGUAGES.find((l) => l.code === next);
    if (getStoredToken() && meta) {
      try {
        await apiFetch("/api/auth/language", {
          method: "PATCH",
          body: JSON.stringify({ preferred_language: meta.backendSyncCode }),
        });
      } catch {
        // ignore network errors
      }
    }
  };

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; refresh_token: string; user: AuthUser }>(
      "/api/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    );
    setStoredTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: Record<string, any>) => {
    const meta = SUPPORTED_LANGUAGES.find((l) => l.code === lang);
    const res = await apiFetch<{ access_token: string; refresh_token: string; user: AuthUser }>(
      "/api/auth/register",
      {
        method: "POST",
        body: JSON.stringify({
          ...payload,
          preferred_language: meta?.backendSyncCode || "en",
        }),
      }
    );
    setStoredTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    clearStoredTokens();
    setUser(null);
  };

  const t = (en: string, ta?: string) => (lang === "ta" && ta ? ta : en);
  const tk = (key: string, fallback?: string) => translateKey(lang, key, fallback);

  return (
    <AuthContext.Provider value={{ user, loading, lang, setLang, login, register, logout, refreshMe, t, tk }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

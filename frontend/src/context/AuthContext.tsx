import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, clearStoredTokens, getStoredToken, setStoredTokens } from "../lib/api";

export type UserRole = "artisan" | "buyer" | "cooperative" | "admin";
export type AppLanguage = "en" | "ta";

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  phone?: string;
  preferred_language: AppLanguage;
  is_demo?: boolean;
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
  t: (en: string, ta: string) => string;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [lang, setLangState] = useState<AppLanguage>(() => {
    const saved = localStorage.getItem("kalai_lang");
    return saved === "ta" ? "ta" : "en";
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
      if (me.preferred_language === "ta" || me.preferred_language === "en") {
        setLangState(me.preferred_language);
      }
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshMe();
  }, []);

  const setLang = async (next: AppLanguage) => {
    setLangState(next);
    localStorage.setItem("kalai_lang", next);
    if (getStoredToken()) {
      try {
        await apiFetch("/api/auth/language", {
          method: "PATCH",
          body: JSON.stringify({ preferred_language: next }),
        });
      } catch {
        // ignore if offline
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
    if (res.user.preferred_language) {
      setLangState(res.user.preferred_language);
    }
    return res.user;
  };

  const register = async (payload: Record<string, any>) => {
    const res = await apiFetch<{ access_token: string; refresh_token: string; user: AuthUser }>(
      "/api/auth/register",
      {
        method: "POST",
        body: JSON.stringify(payload),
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

  const t = (en: string, ta: string) => (lang === "ta" ? ta : en);

  return (
    <AuthContext.Provider value={{ user, loading, lang, setLang, login, register, logout, refreshMe, t }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

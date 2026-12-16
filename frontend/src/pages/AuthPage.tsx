import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Lock, UserCheck, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import kalaiLogo from "../assets/kalai-logo.jpg";

// One-click demo sign-in (fictional accounts). Hide in production builds with VITE_SHOW_DEMO_LOGINS=false.
const SHOW_DEMO_LOGINS = import.meta.env.VITE_SHOW_DEMO_LOGINS !== "false";

const ROLE_PORTAL_ACCOUNTS = [
  { label: "Lakshmi · Handloom & Embroidery (Kanchipuram)", email: "lakshmi@demo.kalaiconnect.in" },
  { label: "Meena · Hand Embroidery Circle (Madurai)", email: "meena@demo.kalaiconnect.in" },
  { label: "Revathi · Terracotta Artisan (Manamadurai)", email: "revathi@demo.kalaiconnect.in" },
  { label: "Chennai Boutique · Buyer Studio", email: "chennaiboutique@demo.kalaiconnect.in" },
];

export const AuthPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialMode = params.get("mode") === "register" ? "register" : "login";
  const initialRole = (params.get("role") as "artisan" | "buyer" | "cooperative") || "artisan";

  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [role, setRole] = useState<"artisan" | "buyer" | "cooperative">(
    ["artisan", "buyer"].includes(initialRole) ? initialRole : "artisan"
  );
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [village, setVillage] = useState("Kanchipuram");
  const [primaryCraft, setPrimaryCraft] = useState("Handloom & Embroidery");
  const [weeklyCap, setWeeklyCap] = useState(50);
  const [orgName, setOrgName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const redirectForRole = (r: string) => {
    if (r === "artisan") navigate("/artisan");
    else if (r === "buyer") navigate("/buyer");
    else if (r === "cooperative") navigate("/cooperative");
    else navigate("/admin");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user =
        mode === "login"
          ? await login(email, password)
          : await register({
              email,
              password,
              full_name: fullName,
              role,
              village,
              primary_craft: primaryCraft,
              weekly_capacity_units: Number(weeklyCap),
              organization_name: orgName || fullName,
            });
      redirectForRole(user.role);
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  const handleQuickSignIn = async (sampleEmail: string) => {
    setError("");
    setBusy(true);
    try {
      const user = await login(sampleEmail, "KalaiDemo2026!");
      redirectForRole(user.role);
    } catch (err: any) {
      setError(err.message || "Sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen pt-24 pb-16 bg-ivory heritage-paper-texture px-4">
      <div className="max-w-5xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-7 bg-white rounded-3xl border border-sand p-8 shadow-heritage">
          <div className="flex items-center justify-between gap-4 mb-6">
            <div className="flex items-center gap-3.5">
              <img
                src={kalaiLogo}
                alt="KALAI logo"
                className="w-11 h-11 object-contain rounded-xl bg-[#FCF9F2] p-0.5 border border-gold/40 shadow-sm shrink-0"
              />
              <div>
                <span className="text-xs font-bold uppercase tracking-widest text-terracotta">
                  KALAI · {mode === "login" ? "SIGN IN" : "CREATE ACCOUNT"}
                </span>
                <h1 className="font-serif text-2xl sm:text-3xl font-bold text-espresso mt-0.5">
                  {mode === "login" ? "Sign In to Your Studio" : "Join KALAI"}
                </h1>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setMode(mode === "login" ? "register" : "login")}
              className="text-xs font-semibold text-terracotta underline"
            >
              {mode === "login" ? "New here? Register" : "Already have an account? Sign In"}
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-red-50 border border-terracotta/40 text-sm text-red-900">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <>
                <div>
                  <label className="block text-xs font-bold uppercase text-walnut mb-1.5">Select Your Role</label>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { id: "artisan", label: "Artisan" },
                      { id: "buyer", label: "Buyer" },
                    ].map((r) => (
                      <button
                        key={r.id}
                        type="button"
                        onClick={() => setRole(r.id as any)}
                        className={`py-2.5 px-3 rounded-xl text-sm font-semibold border transition-colors ${
                          role === r.id
                            ? "bg-terracotta text-white border-terracotta"
                            : "bg-ivory text-espresso border-sand hover:border-terracotta"
                        }`}
                      >
                        {r.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-walnut mb-1">Full Name</label>
                  <input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Lakshmi Sundaram"
                    className="w-full px-4 py-2.5 rounded-xl border border-sand bg-ivory/60 focus:outline-none focus:border-terracotta"
                  />
                </div>

                {role === "artisan" && (
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-walnut mb-1">Village / Cluster</label>
                      <input
                        value={village}
                        onChange={(e) => setVillage(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory/60 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-walnut mb-1">Primary Craft</label>
                      <input
                        value={primaryCraft}
                        onChange={(e) => setPrimaryCraft(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory/60 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-walnut mb-1">Weekly Capacity</label>
                      <input
                        type="number"
                        min={1}
                        value={weeklyCap}
                        onChange={(e) => setWeeklyCap(Number(e.target.value))}
                        className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory/60 text-sm"
                      />
                    </div>
                  </div>
                )}

                {(role === "buyer" || role === "cooperative") && (
                  <div>
                    <label className="block text-xs font-semibold text-walnut mb-1">
                      {role === "buyer" ? "Boutique / Organization Name" : "Cooperative Name"}
                    </label>
                    <input
                      value={orgName}
                      onChange={(e) => setOrgName(e.target.value)}
                      placeholder={role === "buyer" ? "e.g. Chennai Heritage Boutique" : "e.g. Kanchipuram Weavers Sangam"}
                      className="w-full px-4 py-2.5 rounded-xl border border-sand bg-ivory/60"
                    />
                  </div>
                )}
              </>
            )}

            <div>
              <label className="block text-xs font-semibold text-walnut mb-1">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-4 py-2.5 rounded-xl border border-sand bg-ivory/60 focus:outline-none focus:border-terracotta"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-walnut mb-1">Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-4 py-2.5 rounded-xl border border-sand bg-ivory/60 focus:outline-none focus:border-terracotta"
              />
            </div>

            <button
              type="submit"
              disabled={busy}
              className="w-full py-3.5 rounded-full bg-terracotta text-white font-semibold hover:bg-walnut transition-colors inline-flex items-center justify-center gap-2 shadow-loom disabled:opacity-60"
            >
              {mode === "login" ? <Lock className="w-4 h-4" /> : <UserPlus className="w-4 h-4" />}
              {busy ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account & Enter Studio"}
            </button>
          </form>
        </div>

        {/* Right: Quick Role Access */}
        <div className="lg:col-span-5 bg-cream rounded-3xl border border-sand p-7 space-y-4">
          <h2 className="font-serif text-xl font-bold text-espresso flex items-center gap-2">
            <UserCheck className="w-5 h-5 text-terracotta" />
            Quick Workspace Access
          </h2>
          {SHOW_DEMO_LOGINS && (<>
          <p className="text-xs text-walnut leading-relaxed">
            Explore the Artisan and Buyer workspaces directly with pre-configured demo profiles.
          </p>
          <div className="space-y-2.5">
            {ROLE_PORTAL_ACCOUNTS.map((d) => (
              <button
                key={d.email}
                disabled={busy}
                onClick={() => handleQuickSignIn(d.email)}
                className="w-full text-left px-4 py-3 rounded-2xl bg-white border border-sand hover:border-terracotta transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="text-sm font-semibold text-espresso">{d.label}</div>
                  <div className="text-[11px] text-walnut">{d.email}</div>
                </div>
                <ArrowRight className="w-4 h-4 text-terracotta group-hover:translate-x-1 transition-transform" />
              </button>
            ))}
          </div>
          </>)}
          <div className="pt-3 border-t border-sand text-xs text-walnut">
            Platform Governance?{" "}
            <a href="/admin-login" className="text-terracotta font-semibold underline">
              Authorized Officer Portal →
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};

import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Lock, Sparkles, UserPlus } from "lucide-react";
import { DemoBadge } from "../components/common/Badges";
import { useAuth } from "../context/AuthContext";

const DEMO_USERS = [
  { label: "Lakshmi (Artisan · Kanchipuram)", email: "lakshmi@demo.kalaiconnect.in", role: "artisan" },
  { label: "Meena (Artisan · Madurai)", email: "meena@demo.kalaiconnect.in", role: "artisan" },
  { label: "Revathi (Artisan · Terracotta)", email: "revathi@demo.kalaiconnect.in", role: "artisan" },
  { label: "Chennai Boutique (Buyer)", email: "chennaiboutique@demo.kalaiconnect.in", role: "buyer" },
  { label: "TN Craft Collective (Cooperative)", email: "collective@demo.kalaiconnect.in", role: "cooperative" },
];

export const AuthPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialMode = params.get("mode") === "register" ? "register" : "login";
  const initialRole = (params.get("role") as "artisan" | "buyer" | "cooperative") || "artisan";

  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [role, setRole] = useState<"artisan" | "buyer" | "cooperative">(
    ["artisan", "buyer", "cooperative"].includes(initialRole) ? initialRole : "artisan"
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

  const handleDemoLogin = async (demoEmail: string) => {
    setError("");
    setBusy(true);
    try {
      const user = await login(demoEmail, "KalaiDemo2026!");
      redirectForRole(user.role);
    } catch (err: any) {
      setError(err.message || "Demo login failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen pt-24 pb-16 bg-ivory heritage-paper-texture px-4">
      <div className="max-w-5xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Form */}
        <div className="lg:col-span-7 bg-white rounded-3xl border border-sand p-8 shadow-heritage">
          <div className="flex items-center justify-between mb-6">
            <div>
              <span className="text-xs font-bold uppercase tracking-widest text-terracotta">
                KALAI CONNECT AI · {mode === "login" ? "SIGN IN" : "ROLE ONBOARDING"}
              </span>
              <h1 className="font-serif text-3xl font-bold text-espresso mt-1">
                {mode === "login" ? "Welcome Back to Your Studio" : "Join the Living Craft Network"}
              </h1>
            </div>
            <button
              type="button"
              onClick={() => setMode(mode === "login" ? "register" : "login")}
              className="text-xs font-semibold text-terracotta underline"
            >
              {mode === "login" ? "New? Register" : "Already registered? Login"}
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
                  <label className="block text-xs font-bold uppercase text-walnut mb-1.5">Choose Your Role</label>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { id: "artisan", label: "Artisan" },
                      { id: "buyer", label: "Buyer" },
                      { id: "cooperative", label: "Cooperative" },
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

        {/* Right: Part 16 Demo Scenario Quick Sign-in */}
        <div className="lg:col-span-5 bg-cream rounded-3xl border border-sand p-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-xl font-bold text-espresso flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-terracotta" />
              Interactive Demo Personas
            </h2>
            <DemoBadge />
          </div>
          <p className="text-xs text-walnut leading-relaxed">
            Explore the complete 21-step GAVS Hackathon scenario (Voice-to-Business, Profit Guardian, 1,000-Bag
            Collective Split, What-If Studio, Delay Early Warning, and Living Heritage Magazine) with seeded fictional accounts.
          </p>
          <div className="space-y-2.5">
            {DEMO_USERS.map((d) => (
              <button
                key={d.email}
                disabled={busy}
                onClick={() => handleDemoLogin(d.email)}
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
          <div className="pt-3 border-t border-sand text-xs text-walnut">
            Verification Officer?{" "}
            <a href="/admin-login" className="text-terracotta font-semibold underline">
              Protected Admin Portal →
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};

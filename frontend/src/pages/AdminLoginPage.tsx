import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import kalaiLogo from "../assets/kalai-logo.jpg";

export const AdminLoginPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user = await login(email, password);
      if (user.role !== "admin") {
        setError("This portal is restricted to authorized Verification Officers.");
        return;
      }
      navigate("/admin");
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen pt-28 pb-16 bg-espresso text-ivory px-4 flex items-center justify-center">
      <div className="max-w-md w-full bg-ivory text-espresso rounded-3xl border-2 border-gold p-8 shadow-2xl">
        <div className="flex items-center gap-3.5 mb-5">
          <img
            src={kalaiLogo}
            alt="KALAI logo"
            className="w-12 h-12 object-contain rounded-xl bg-[#FCF9F2] p-0.5 border border-gold/40 shadow-sm shrink-0"
          />
          <div>
            <div className="text-[11px] font-bold uppercase tracking-widest text-terracotta inline-flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5" /> KALAI Governance
            </div>
            <h1 className="font-serif text-2xl font-bold">Verification Officer Portal</h1>
          </div>
        </div>
        <p className="text-xs text-walnut mb-5">
          Authorized governance access only. Public administrator registration is disabled.
        </p>

        {error && <div className="mb-4 p-3 rounded-xl bg-red-50 border border-terracotta text-xs text-red-900">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-walnut mb-1">Officer Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="officer@kalaiconnect.in"
              className="w-full px-4 py-2.5 rounded-xl border border-sand bg-white"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-walnut mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter officer password"
              className="w-full px-4 py-2.5 rounded-xl border border-sand bg-white"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-3 rounded-full bg-espresso text-gold font-bold hover:bg-terracotta hover:text-white transition-colors"
          >
            {busy ? "Verifying..." : "Authenticate & Open Console"}
          </button>
        </form>
      </div>
    </div>
  );
};

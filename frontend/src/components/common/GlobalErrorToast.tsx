import React, { useEffect, useState } from "react";
import { AlertTriangle, X } from "lucide-react";

/**
 * Many dashboard buttons run async requests without their own try/catch. Without this, a failed request
 * silently does nothing. This surfaces every unhandled failure to the user with the real reason.
 */
export const GlobalErrorToast: React.FC = () => {
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    const onRejection = (e: PromiseRejectionEvent) => {
      const m = e.reason?.message || String(e.reason || "");
      if (!m) return;
      setMsg(m);
      window.setTimeout(() => setMsg((cur) => (cur === m ? null : cur)), 7000);
    };
    window.addEventListener("unhandledrejection", onRejection);
    return () => window.removeEventListener("unhandledrejection", onRejection);
  }, []);
  if (!msg) return null;
  return (
    <div role="alert" className="fixed bottom-5 right-5 z-[9999] max-w-md flex items-start gap-3 p-4 rounded-2xl bg-red-50 border border-red-300 text-red-900 shadow-xl">
      <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
      <p className="text-sm flex-1">{msg}</p>
      <button aria-label="Dismiss" onClick={() => setMsg(null)}><X className="w-4 h-4" /></button>
    </div>
  );
};

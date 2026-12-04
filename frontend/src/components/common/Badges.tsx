import React from "react";
import { AlertTriangle, CheckCircle2, Eye, FileCheck, HelpCircle, Sparkles } from "lucide-react";

export const EvidenceBadge: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, { label: string; cls: string; icon: React.ReactNode }> = {
    HUMAN_VERIFIED: {
      label: "HUMAN VERIFIED",
      cls: "bg-sage text-espresso border-olive",
      icon: <CheckCircle2 className="w-3.5 h-3.5 text-olive" />,
    },
    DOCUMENT_SUPPORTED: {
      label: "DOCUMENT SUPPORTED",
      cls: "bg-cream text-espresso border-gold",
      icon: <FileCheck className="w-3.5 h-3.5 text-walnut" />,
    },
    AI_OBSERVED: {
      label: "AI OBSERVED",
      cls: "bg-amber-50 text-walnut border-gold/70",
      icon: <Eye className="w-3.5 h-3.5 text-gold" />,
    },
    DECLARED: {
      label: "DECLARED BY ARTISAN",
      cls: "bg-ivory text-espresso border-sand",
      icon: <Sparkles className="w-3.5 h-3.5 text-terracotta" />,
    },
    NOT_VERIFIED: {
      label: "NOT VERIFIED",
      cls: "bg-stone-100 text-stone-600 border-stone-300",
      icon: <HelpCircle className="w-3.5 h-3.5" />,
    },
  };
  const cfg = map[status] || map.NOT_VERIFIED;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${cfg.cls}`}>
      {cfg.icon}
      {cfg.label}
    </span>
  );
};

export const PromiseConfidenceBadge: React.FC<{
  level: string;
  explanation?: string;
  score?: number;
}> = ({ level, explanation, score }) => {
  const styles: Record<string, string> = {
    HIGH: "bg-sage text-espresso border-olive",
    MEDIUM: "bg-amber-50 text-walnut border-gold",
    LOW: "bg-red-50 text-red-900 border-terracotta",
  };
  return (
    <div className="space-y-1">
      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${styles[level] || styles.MEDIUM}`}>
        {level === "LOW" ? <AlertTriangle className="w-3.5 h-3.5 text-terracotta" /> : <CheckCircle2 className="w-3.5 h-3.5 text-olive" />}
        Promise Confidence: {level}{score !== undefined ? ` (${score}/100)` : ""}
      </span>
      {explanation && <p className="text-xs text-walnut leading-snug">{explanation}</p>}
    </div>
  );
};

export const DemoBadge: React.FC = () => (
  <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider bg-cream text-walnut border border-sand">
    Demo Data
  </span>
);

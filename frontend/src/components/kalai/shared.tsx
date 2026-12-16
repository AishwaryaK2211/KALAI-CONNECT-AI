import React, { useRef, useState } from "react";
import { Loader2, Mic, Square, Volume2 } from "lucide-react";
import { getStoredToken } from "../../lib/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export const Card: React.FC<{ title?: string; subtitle?: string; children: React.ReactNode; className?: string }> = ({
  title, subtitle, children, className = "",
}) => (
  <section className={`p-5 sm:p-6 rounded-3xl bg-white border border-sand shadow-sm ${className}`}>
    {title && <h3 className="font-display text-lg font-bold text-espresso">{title}</h3>}
    {subtitle && <p className="text-xs text-walnut mt-1 mb-3">{subtitle}</p>}
    {children}
  </section>
);

export const NumField: React.FC<{ label: string; value: string | number; onChange: (v: string) => void; hint?: string; step?: string }> = ({
  label, value, onChange, hint, step = "any",
}) => (
  <label className="block">
    <span className="text-xs font-semibold text-walnut">{label}</span>
    <input
      type="number" min="0" step={step} value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory focus:outline-none focus:ring-2 focus:ring-terracotta/40"
    />
    {hint && <span className="text-[11px] text-walnut/70">{hint}</span>}
  </label>
);

export const TextField: React.FC<{ label: string; value: string; onChange: (v: string) => void; placeholder?: string }> = ({
  label, value, onChange, placeholder,
}) => (
  <label className="block">
    <span className="text-xs font-semibold text-walnut">{label}</span>
    <input
      value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)}
      className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory focus:outline-none focus:ring-2 focus:ring-terracotta/40"
    />
  </label>
);

export const PrimaryButton: React.FC<React.ButtonHTMLAttributes<HTMLButtonElement> & { busy?: boolean }> = ({ busy, children, className = "", ...rest }) => (
  <button
    {...rest}
    disabled={busy || rest.disabled}
    className={`inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-2xl bg-terracotta text-white text-sm font-semibold hover:bg-espresso transition disabled:opacity-50 ${className}`}
  >
    {busy && <Loader2 className="w-4 h-4 animate-spin" />}
    {children}
  </button>
);

export const ErrorNote: React.FC<{ msg?: string | null }> = ({ msg }) =>
  msg ? <p role="alert" className="mt-3 p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800">{msg}</p> : null;

export const inr = (n: number | null | undefined) =>
  n === null || n === undefined ? "—" : `₹${Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

/** Upload audio to the backend (Groq Whisper). */
export async function transcribeBlob(blob: Blob, language: string): Promise<{ transcript: string; provider: string; status: string; note?: string }> {
  const form = new FormData();
  form.append("file", blob, blob.type.includes("ogg") ? "voice.ogg" : blob.type.includes("mp4") ? "voice.m4a" : "voice.webm");
  form.append("language", language);
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/speech/transcribe`, {
    method: "POST", body: form, headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Transcription failed (${res.status})`);
  return data;
}

/** Voice recorder: records with MediaRecorder, then transcribes on the server. */
export const VoiceRecorder: React.FC<{ language: string; onTranscript: (t: string, audio: Blob) => void; label?: string }> = ({
  language, onTranscript, label = "Speak",
}) => {
  const [state, setState] = useState<"idle" | "recording" | "working">("idle");
  const [err, setErr] = useState<string | null>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);

  const start = async () => {
    setErr(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunks.current = [];
      mr.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks.current, { type: mr.mimeType || "audio/webm" });
        setState("working");
        try {
          const r = await transcribeBlob(blob, language);
          if (!r.transcript) throw new Error(r.note || "No speech was recognised. Please try again.");
          onTranscript(r.transcript, blob);
        } catch (e: any) {
          setErr(e.message);
        } finally {
          setState("idle");
        }
      };
      rec.current = mr;
      mr.start();
      setState("recording");
    } catch {
      setErr("Microphone permission is needed to record your voice.");
    }
  };

  return (
    <div className="inline-flex flex-col">
      {state === "recording" ? (
        <button type="button" onClick={() => rec.current?.stop()} aria-label="Stop recording"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-red-600 text-white text-sm font-semibold animate-pulse">
          <Square className="w-4 h-4" /> Stop
        </button>
      ) : (
        <button type="button" onClick={start} disabled={state === "working"} aria-label={label}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-espresso text-gold text-sm font-semibold disabled:opacity-50">
          {state === "working" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Mic className="w-4 h-4" />}
          {state === "working" ? "Transcribing…" : label}
        </button>
      )}
      {err && <span className="text-xs text-red-700 mt-1">{err}</span>}
    </div>
  );
};

const LOCALES: Record<string, string> = { ta: "ta-IN", en: "en-IN", hi: "hi-IN", te: "te-IN", kn: "kn-IN", ml: "ml-IN", bn: "bn-IN", mr: "mr-IN", gu: "gu-IN" };

/** Speak text: server TTS (ElevenLabs) when signed in and available, otherwise browser speech synthesis. */
// Once the server voice reports unavailable (ElevenLabs off/blocked), use the browser voice for the rest of the session.
let serverVoiceUnavailable = false;

export async function speak(text: string, lang = "en") {
  const token = getStoredToken();
  if (token && !serverVoiceUnavailable) {
    try {
      const res = await fetch(`${API_BASE}/api/speech/tts`, {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify({ text }),
      });
      if (res.ok) {
        const url = URL.createObjectURL(await res.blob());
        await new Audio(url).play();
        return;
      }
      if (res.status === 503) serverVoiceUnavailable = true;
    } catch {
      /* fall back */
    }
  }
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LOCALES[lang] || "en-IN";
    window.speechSynthesis.speak(u);
  }
}

export const SpeakerButton: React.FC<{ text?: string; fetchText?: () => Promise<string>; lang?: string; label?: string }> = ({
  text, fetchText, lang = "en", label = "Listen to introduction",
}) => {
  const [busy, setBusy] = useState(false);
  return (
    <button type="button" aria-label={label} title={label} disabled={busy}
      onClick={async () => {
        setBusy(true);
        try { await speak(text ?? (fetchText ? await fetchText() : ""), lang); } finally { setBusy(false); }
      }}
      className="inline-flex items-center justify-center w-9 h-9 rounded-full bg-gold/20 text-espresso hover:bg-gold/40 border border-gold/50 disabled:opacity-50">
      {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Volume2 className="w-4 h-4" />}
    </button>
  );
};

export const LANGS = [
  { code: "ta", label: "தமிழ்" }, { code: "en", label: "English" }, { code: "hi", label: "हिन्दी" }, { code: "te", label: "తెలుగు" },
  { code: "kn", label: "ಕನ್ನಡ" }, { code: "ml", label: "മലയാളം" }, { code: "bn", label: "বাংলা" }, { code: "mr", label: "मराठी" },
];

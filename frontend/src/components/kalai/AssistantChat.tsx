import React, { useEffect, useRef, useState } from "react";
import { History, Plus, Send, Sparkles } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { Card, LANGS, SpeakerButton, VoiceRecorder } from "./shared";

type Msg = { role: "user" | "assistant"; content: string; provider?: string };

const STARTERS: Record<"artisan" | "buyer", string[]> = {
  artisan: ["How are my orders and enquiries?", "Is my price for my products sustainable?", "What is my Trust Passport status?", "A buyer cancelled — how do I recover?"],
  buyer: ["Show me handloom cotton bags", "How do I verify an artisan?", "I need 200 pieces for a corporate gift order", "Where are my orders?"],
};

export const AssistantChat: React.FC<{ kind: "artisan" | "buyer"; defaultLanguage?: string }> = ({ kind, defaultLanguage = "en" }) => {
  const [lang, setLang] = useState(defaultLanguage === "ta" ? "ta" : defaultLanguage);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [convId, setConvId] = useState<number | null>(null);
  const [convs, setConvs] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [actions, setActions] = useState<string[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  const loadConvs = () => apiFetch<any[]>(`/api/assistant/${kind}/conversations`).then(setConvs).catch(() => setConvs([]));
  useEffect(() => { loadConvs(); }, [kind]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, busy]);

  const openConv = async (id: number) => {
    setConvId(id); setNotice(null); setActions([]);
    setMsgs(await apiFetch<Msg[]>(`/api/assistant/conversations/${id}/messages`));
  };

  const send = async (text: string) => {
    const t = text.trim();
    if (!t || busy) return;
    setInput(""); setBusy(true); setNotice(null);
    setMsgs((m) => [...m, { role: "user", content: t }]);
    try {
      const r = await apiFetch<any>(`/api/assistant/${kind}/chat`, {
        method: "POST", body: JSON.stringify({ message: t, conversation_id: convId, language: lang }),
      });
      setConvId(r.conversation_id);
      setMsgs((m) => [...m, { role: "assistant", content: r.reply, provider: r.provider }]);
      setActions(r.suggested_actions || []);
      if (r.ai_unavailable_reason) setNotice(`AI answer unavailable: ${r.ai_unavailable_reason} Showing your live data instead.`);
      if (!convId) loadConvs();
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "assistant", content: `Sorry — ${e.message}` }]);
    } finally { setBusy(false); }
  };

  return (
    <Card className="!p-0 overflow-hidden">
      <div className="grid lg:grid-cols-[220px_1fr] min-h-[560px]">
        <aside className="hidden lg:flex flex-col border-r border-sand bg-ivory/60 p-3 gap-2">
          <button onClick={() => { setConvId(null); setMsgs([]); setActions([]); setNotice(null); }}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-xl bg-terracotta text-white text-sm font-semibold"><Plus className="w-4 h-4" /> New chat</button>
          <p className="text-[11px] uppercase tracking-wide text-walnut mt-2 flex items-center gap-1"><History className="w-3 h-3" /> History</p>
          {convs.length === 0 && <p className="text-xs text-walnut/70">No conversations yet.</p>}
          {convs.map((c) => (
            <button key={c.id} onClick={() => openConv(c.id)}
              className={`text-left text-xs px-2 py-2 rounded-lg truncate ${c.id === convId ? "bg-white border border-terracotta" : "hover:bg-white"}`}>{c.title}</button>
          ))}
        </aside>
        <div className="flex flex-col">
          <header className="flex items-center justify-between gap-2 px-4 py-3 border-b border-sand">
            <div className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-full bg-espresso text-gold flex items-center justify-center"><Sparkles className="w-4 h-4" /></span>
              <div><p className="font-bold text-espresso text-sm">KALAI {kind === "artisan" ? "Artisan" : "Buyer"} Assistant</p>
                <p className="text-[11px] text-walnut">Answers from your real KALAI data only</p></div>
            </div>
            <select aria-label="Assistant language" value={lang} onChange={(e) => setLang(e.target.value)} className="text-xs border border-sand rounded-lg px-2 py-1 bg-ivory">
              {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
            </select>
          </header>
          <div className="flex-1 overflow-y-auto p-4 space-y-3 max-h-[440px]" aria-live="polite">
            {msgs.length === 0 && (
              <div className="grid sm:grid-cols-2 gap-2">
                {STARTERS[kind].map((s) => (
                  <button key={s} onClick={() => send(s)} className="text-left text-sm p-3 rounded-2xl border border-sand hover:border-terracotta bg-ivory/50">{s}</button>
                ))}
              </div>
            )}
            {msgs.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[85%] px-4 py-2.5 rounded-2xl text-sm whitespace-pre-wrap ${m.role === "user" ? "bg-terracotta text-white rounded-br-sm" : "bg-ivory border border-sand text-espresso rounded-bl-sm"}`}>
                  {m.content}
                  {m.role === "assistant" && <div className="mt-1 flex justify-end"><SpeakerButton text={m.content} lang={lang} label="Read aloud" /></div>}
                </div>
              </div>
            ))}
            {busy && <div className="text-xs text-walnut animate-pulse">Assistant is thinking…</div>}
            <div ref={endRef} />
          </div>
          {notice && <p className="mx-4 mb-2 text-xs p-2 rounded-lg bg-amber-50 border border-amber-200 text-amber-900">{notice}</p>}
          {actions.length > 0 && (
            <div className="px-4 pb-2 flex flex-wrap gap-2">{actions.map((a) => (
              <button key={a} onClick={() => send(a)} className="text-xs px-3 py-1 rounded-full border border-gold/60 bg-gold/10 text-espresso">{a}</button>
            ))}</div>
          )}
          <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex items-center gap-2 p-3 border-t border-sand">
            <VoiceRecorder language={lang} label="Voice" onTranscript={(t) => send(t)} />
            <input value={input} onChange={(e) => setInput(e.target.value)} aria-label="Message"
              placeholder={lang === "ta" ? "உங்கள் கேள்வியை எழுதுங்கள்…" : "Type your question…"}
              className="flex-1 px-4 py-2.5 rounded-2xl border border-sand bg-ivory focus:outline-none focus:ring-2 focus:ring-terracotta/40" />
            <button type="submit" aria-label="Send" disabled={busy || !input.trim()} className="p-3 rounded-2xl bg-terracotta text-white disabled:opacity-40"><Send className="w-4 h-4" /></button>
          </form>
        </div>
      </div>
    </Card>
  );
};

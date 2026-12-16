import React, { useEffect, useState } from "react";
import { BadgeCheck, ExternalLink, ShieldAlert } from "lucide-react";
import { apiFetch, uploadFile } from "../../lib/api";
import { Card, ErrorNote, LANGS, NumField, PrimaryButton, TextField, VoiceRecorder, inr } from "./shared";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

/* ---------------- Trust Passport ---------------- */
export const TrustPassportPanel: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [docType, setDocType] = useState("pahchan_card");
  const [idNo, setIdNo] = useState("");
  const [notes, setNotes] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => apiFetch("/api/trust/me").then(setData).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const submit = async () => {
    if (!file) { setErr("Choose a photo or PDF of your document."); return; }
    setErr(null); setOk(null); setBusy(true);
    try {
      const form = new FormData();
      form.append("document_type", docType); form.append("id_number", idNo); form.append("notes", notes); form.append("file", file);
      const r = await apiFetch<any>("/api/trust/credentials", { method: "POST", body: form });
      setOk(`Submitted for manual review. Stored ID: ${r.masked_id || "not provided"}.`);
      setFile(null); setIdNo(""); load();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  const p = data?.passport;
  return (
    <div className="grid lg:grid-cols-2 gap-6">
      <Card title="KALAI Trust Passport" subtitle={data?.disclaimer}>
        {p ? (
          <div className="rounded-3xl p-5 bg-gradient-to-br from-espresso to-walnut text-ivory">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-[11px] uppercase tracking-widest text-gold">KALAI Artisan ID</p>
                <p className="text-2xl font-bold font-display">{p.kalai_artisan_id}</p>
                <p className="mt-2 inline-flex items-center gap-1 text-xs px-2 py-1 rounded-full bg-gold/20 text-gold"><BadgeCheck className="w-3 h-3" /> {p.status === "active" ? "Verified by platform review" : p.status}</p>
                <p className="text-[11px] mt-2 text-ivory/70">Issued {new Date(p.issued_at).toLocaleDateString()}</p>
              </div>
              {p.qr_svg_url && <img src={`${API_BASE}${p.qr_svg_url}`} alt="Trust Passport QR code" className="w-28 h-28 bg-white rounded-xl p-1" />}
            </div>
            <a href={`/trust/${p.kalai_artisan_id}`} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-1 text-sm text-gold underline">Open public passport <ExternalLink className="w-3 h-3" /></a>
          </div>
        ) : (
          <p className="p-3 rounded-2xl bg-ivory border border-sand text-sm text-walnut">
            Status: <b className="text-espresso">{data?.verification_status ?? "…"}</b>. Your passport is issued after an admin approves your submitted documents.
          </p>
        )}
        <h4 className="font-semibold text-espresso mt-5 mb-2 text-sm">Verification history</h4>
        {(data?.submissions || []).length === 0 && <p className="text-xs text-walnut">No submissions yet.</p>}
        <ul className="space-y-2">{(data?.submissions || []).map((s: any) => (
          <li key={s.id} className="text-xs p-2 rounded-xl border border-sand flex justify-between gap-2">
            <span>{s.document_type.replace(/_/g, " ")} · {new Date(s.submitted_at).toLocaleDateString()}{s.reviewer_notes ? ` — “${s.reviewer_notes}”` : ""}</span>
            <span className={`font-bold ${s.status === "approved" ? "text-green-700" : s.status === "rejected" ? "text-red-700" : "text-amber-700"}`}>{s.status.replace("_", " ")}</span>
          </li>
        ))}</ul>
      </Card>
      <Card title="Submit your artisan credential" subtitle="Upload your existing government artisan ID (e.g. PAHCHAN card). It is stored privately and only reviewers can open it. Only the last 4 characters of the number are kept.">
        <label className="block text-xs font-semibold text-walnut">Document type
          <select value={docType} onChange={(e) => setDocType(e.target.value)} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory">
            <option value="pahchan_card">PAHCHAN Artisan Identity Card</option>
            <option value="other_govt_artisan_id">Other government artisan ID</option>
            <option value="cooperative_membership">Cooperative membership proof</option>
            <option value="workshop_evidence">Workshop / craft evidence</option>
          </select>
        </label>
        <div className="mt-3"><TextField label="ID number (optional)" value={idNo} onChange={setIdNo} /></div>
        <div className="mt-3"><TextField label="Notes for the reviewer" value={notes} onChange={setNotes} /></div>
        <input type="file" accept="image/jpeg,image/png,image/webp,application/pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} className="mt-3 text-sm" aria-label="Document file" />
        <PrimaryButton className="mt-4 w-full" busy={busy} onClick={submit}>Submit for review</PrimaryButton>
        <ErrorNote msg={err} />
        {ok && <p className="mt-3 p-3 rounded-xl bg-green-50 border border-green-200 text-sm text-green-900">{ok}</p>}
        <p className="mt-3 text-[11px] text-walnut flex gap-1"><ShieldAlert className="w-3 h-3 mt-0.5 shrink-0" /> KALAI does not connect to Aadhaar or any government database. Review is manual.</p>
      </Card>
      <div className="lg:col-span-2"><AchievementsPanel /></div>
    </div>
  );
};

/* ---------------- Achievements ---------------- */
export const AchievementsPanel: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [year, setYear] = useState("");
  const [desc, setDesc] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => apiFetch<any[]>("/api/trust/achievements/mine").then(setRows).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const submit = async () => {
    setErr(null); setBusy(true);
    try {
      const f = new FormData();
      f.append("title", title); f.append("description", desc);
      if (year) f.append("year", year);
      if (file) f.append("file", file);
      await apiFetch("/api/trust/achievements", { method: "POST", body: f });
      setTitle(""); setYear(""); setDesc(""); setFile(null); load();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <Card title="Achievements" subtitle="Awards, certifications or exhibitions. They appear on your passport only after a KALAI reviewer approves them.">
      <div className="grid sm:grid-cols-3 gap-3">
        <TextField label="Title" value={title} onChange={setTitle} placeholder="State Handloom Award" />
        <NumField label="Year" value={year} onChange={setYear} step="1" />
        <TextField label="Details" value={desc} onChange={setDesc} />
      </div>
      <input type="file" accept="image/jpeg,image/png,image/webp,application/pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} className="mt-3 text-sm" aria-label="Achievement evidence" />
      <PrimaryButton className="mt-3" busy={busy} disabled={title.trim().length < 3} onClick={submit}>Submit for review</PrimaryButton>
      <ErrorNote msg={err} />
      <ul className="mt-4 space-y-1">{rows.map((a) => (
        <li key={a.id} className="text-xs flex justify-between p-2 rounded-lg border border-sand"><span>{a.title}{a.year ? ` (${a.year})` : ""}{a.reviewer_notes ? ` — “${a.reviewer_notes}”` : ""}</span>
          <b className={a.status === "approved" ? "text-green-700" : a.status === "rejected" ? "text-red-700" : "text-amber-700"}>{a.status}</b></li>
      ))}</ul>
    </Card>
  );
};

/* ---------------- Craft Story Studio ---------------- */
export const CraftStoryStudio: React.FC<{ products: any[] }> = ({ products }) => {
  const [lang, setLang] = useState("ta");
  const [transcript, setTranscript] = useState("");
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [media, setMedia] = useState<any[]>([]);
  const [productId, setProductId] = useState<string>("");
  const [draft, setDraft] = useState<any>(null);
  const [mine, setMine] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => apiFetch<any[]>("/api/stories/mine").then(setMine).catch(() => setMine([]));
  useEffect(() => { load(); }, []);

  const onVoice = async (t: string, blob: Blob) => {
    setTranscript((p) => (p ? p + " " : "") + t);
    try {
      const f = new File([blob], "narration.webm", { type: "audio/webm" });
      const up = await uploadFile(f, "stories");
      setAudioUrl(up.url);
    } catch { /* narration upload is optional */ }
  };

  const addMedia = async (files: FileList | null) => {
    if (!files) return;
    setErr(null);
    for (const f of Array.from(files).slice(0, 8)) {
      try {
        const up = await uploadFile(f, "stories");
        setMedia((m) => [...m, { url: up.url, kind: f.type.startsWith("video") ? "video" : "image", caption: "" }]);
      } catch (e: any) { setErr(e.message); }
    }
  };

  const makeDraft = async () => {
    setErr(null); setBusy(true);
    try {
      const r = await apiFetch<any>("/api/stories/draft", { method: "POST", body: JSON.stringify({
        transcript, language: lang, product_id: productId ? Number(productId) : null, narration_audio_url: audioUrl, media }) });
      setDraft(r); load();
      if (r.ai_unavailable_reason) setErr(`AI drafting unavailable (${r.ai_unavailable_reason}). Your own words were placed in the story — edit the sections below.`);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  const save = async () => {
    await apiFetch(`/api/stories/${draft.id}`, { method: "PUT", body: JSON.stringify({ title: draft.title, sections: draft.sections, media: draft.media }) });
  };
  const approve = async () => {
    setBusy(true);
    try { await save(); await apiFetch(`/api/stories/${draft.id}/approve`, { method: "POST" }); setDraft(null); setTranscript(""); setMedia([]); load(); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-6">
      <Card title="Tell your craft story" subtitle="Speak in your own language. AI arranges your words into a story — it never adds achievements or history you didn't say. Nothing is published until you approve it.">
        <div className="flex flex-wrap items-center gap-3">
          <select aria-label="Narration language" value={lang} onChange={(e) => setLang(e.target.value)} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm">
            {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>
          <VoiceRecorder language={lang} label="Record my story" onTranscript={onVoice} />
          {audioUrl && <audio controls src={`${API_BASE}${audioUrl}`} className="h-9" />}
        </div>
        <textarea value={transcript} onChange={(e) => setTranscript(e.target.value)} rows={5} aria-label="Story transcript"
          placeholder="Your words appear here. You can also type or correct them."
          className="w-full mt-3 p-3 rounded-2xl border border-sand bg-ivory text-sm" />
        <div className="grid sm:grid-cols-2 gap-3 mt-3">
          <label className="text-xs font-semibold text-walnut">Workshop photos / making-process videos
            <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/webm,video/quicktime" onChange={(e) => addMedia(e.target.files)} className="block mt-1 text-sm" />
          </label>
          <label className="text-xs font-semibold text-walnut">Link to a product (optional)
            <select value={productId} onChange={(e) => setProductId(e.target.value)} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory">
              <option value="">— none —</option>{products.map((p) => <option key={p.id} value={p.id}>{p.title_en}</option>)}
            </select>
          </label>
        </div>
        {media.length > 0 && <div className="flex gap-2 mt-3 flex-wrap">{media.map((m) => m.kind === "video"
          ? <video key={m.url} src={`${API_BASE}${m.url}`} muted className="w-24 h-24 object-cover rounded-xl" />
          : <img key={m.url} src={`${API_BASE}${m.url}`} alt="Story media" className="w-24 h-24 object-cover rounded-xl" />)}</div>}
        <PrimaryButton className="mt-4" busy={busy} disabled={transcript.trim().length < 20} onClick={makeDraft}>Create story draft</PrimaryButton>
        <ErrorNote msg={err} />
      </Card>

      {draft && (
        <Card title="Review your draft" subtitle="Edit anything. Publishing requires your approval.">
          <TextField label="Title" value={draft.title} onChange={(v) => setDraft({ ...draft, title: v })} />
          {["introduction", "journey", "making_process", "cultural_heritage"].map((k) => (
            <label key={k} className="block mt-3 text-xs font-semibold text-walnut capitalize">{k.replace("_", " ")}
              <textarea rows={3} value={draft.sections[k] || ""} onChange={(e) => setDraft({ ...draft, sections: { ...draft.sections, [k]: e.target.value } })}
                className="w-full mt-1 p-3 rounded-2xl border border-sand bg-ivory text-sm font-normal" />
            </label>
          ))}
          <div className="flex gap-3 mt-4">
            <PrimaryButton busy={busy} onClick={approve}>Approve & publish</PrimaryButton>
            <button onClick={async () => { await save(); load(); }} className="px-4 py-2 rounded-2xl border border-sand text-sm">Save draft</button>
          </div>
        </Card>
      )}

      <Card title="My stories">
        {mine.length === 0 && <p className="text-sm text-walnut">No stories yet.</p>}
        <ul className="divide-y divide-sand">{mine.map((s) => (
          <li key={s.id} className="py-2 flex items-center justify-between text-sm gap-2">
            <span className="font-medium text-espresso">{s.title} <span className="text-xs text-walnut">v{s.version}</span></span>
            <span className="flex items-center gap-3">
              <span className={`text-xs font-bold ${s.status === "published" ? "text-green-700" : "text-amber-700"}`}>{s.status}</span>
              {s.status === "published" ? <a className="text-terracotta text-xs underline" href={`/stories/${s.id}`} target="_blank" rel="noreferrer">View</a>
                : <button className="text-terracotta text-xs underline" onClick={() => setDraft({ id: s.id, title: s.title, sections: s.sections, media: s.media })}>Review</button>}
            </span>
          </li>
        ))}</ul>
      </Card>
    </div>
  );
};

/* ---------------- Cancelled Order Rescue ---------------- */
export const RescuePanel: React.FC<{ orders: any[] }> = ({ orders }) => {
  const cancelled = orders.filter((o) => o.status === "cancelled");
  const [rescue, setRescue] = useState<any>(null);
  const [inv, setInv] = useState<Record<string, string>>({ completed_units: "", partial_units: "0", partial_completion_pct: "50", unit_production_cost: "", radius_km: "100" });
  const [mats, setMats] = useState<{ name: string; quantity: string; unit: string; unit_cost: string }[]>([]);
  const [result, setResult] = useState<any>(null);
  const [msg, setMsg] = useState<Record<number, string>>({});
  const [sent, setSent] = useState<Record<number, boolean>>({});
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (v: string) => setInv((p) => ({ ...p, [k]: v }));

  const start = async (id: number) => {
    setErr(null); setResult(null);
    try { setRescue(await apiFetch(`/api/rescue/${id}/start`, { method: "POST" })); } catch (e: any) { setErr(e.message); }
  };
  const analyse = async () => {
    setErr(null); setBusy(true);
    try {
      setResult(await apiFetch(`/api/rescue/${rescue.rescue_id}/confirm-inventory`, { method: "POST", body: JSON.stringify({
        ...Object.fromEntries(Object.entries(inv).map(([k, v]) => [k, Number(v)])),
        unused_materials: mats.filter((m) => m.name).map((m) => ({ ...m, quantity: Number(m.quantity), unit_cost: Number(m.unit_cost) })),
      }) }));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const contact = async (buyerId: number) => {
    try {
      await apiFetch(`/api/rescue/${rescue.rescue_id}/approve-contact`, { method: "POST", body: JSON.stringify({ buyer_id: buyerId, message: msg[buyerId] || "" }) });
      setSent((s) => ({ ...s, [buyerId]: true }));
    } catch (e: any) { setErr(e.message); }
  };

  return (
    <Card title="Cancelled Order Rescue" subtitle="When a buyer cancels after you started, recover value from finished work and materials. KALAI never invents buyers and never contacts anyone without your approval.">
      {cancelled.length === 0 && <p className="text-sm text-walnut">No cancelled orders. 🎉</p>}
      <div className="flex flex-wrap gap-2">{cancelled.map((o) => (
        <button key={o.id} onClick={() => start(o.id)} className={`px-3 py-2 rounded-xl border text-sm ${rescue?.order?.id === o.id ? "border-terracotta bg-terracotta/10" : "border-sand"}`}>
          {o.order_code} · {o.title}
        </button>
      ))}</div>
      {rescue && (
        <div className="mt-4 space-y-3">
          <p className="text-sm text-espresso">Your share: {rescue.order.your_quantity} units at {inr(rescue.order.your_unit_payout)}. {rescue.next_step}</p>
          {rescue.production_record.length > 0 && <p className="text-xs text-walnut">Recorded stages: {rescue.production_record.map((m: any) => `${m.stage} (${m.status})`).join(", ")}</p>}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <NumField label="Finished units" value={inv.completed_units} onChange={set("completed_units")} />
            <NumField label="Partly made units" value={inv.partial_units} onChange={set("partial_units")} />
            <NumField label="Partly made: % done" value={inv.partial_completion_pct} onChange={set("partial_completion_pct")} />
            <NumField label="Your cost per unit ₹" value={inv.unit_production_cost} onChange={set("unit_production_cost")} />
            <NumField label="Search radius km" value={inv.radius_km} onChange={set("radius_km")} />
          </div>
          <p className="text-xs font-bold text-espresso">Unused materials</p>
          {mats.map((m, i) => (
            <div key={i} className="grid grid-cols-4 gap-2">
              <TextField label="Material" value={m.name} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, name: v } : x))} />
              <NumField label="Qty" value={m.quantity} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, quantity: v } : x))} />
              <TextField label="Unit" value={m.unit} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, unit: v } : x))} />
              <NumField label="Cost/unit ₹" value={m.unit_cost} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, unit_cost: v } : x))} />
            </div>
          ))}
          <button className="text-xs text-terracotta font-semibold" onClick={() => setMats([...mats, { name: "", quantity: "", unit: "unit", unit_cost: "" }])}>+ Add material</button>
          <div><PrimaryButton busy={busy} onClick={analyse}>Confirm inventory & find options</PrimaryButton></div>
        </div>
      )}
      <ErrorNote msg={err} />
      {result && (
        <div className="mt-5 space-y-3">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {[["Finished goods", result.exposure.finished_goods_cost], ["Partial work", result.exposure.partial_work_cost],
              ["Unused materials", result.exposure.unused_material_cost], ["Total exposure", result.exposure.total_exposure]].map(([k, v]) => (
              <div key={k as string} className="p-3 rounded-2xl bg-ivory border border-sand"><p className="text-[11px] text-walnut">{k}</p><p className="font-bold">{inr(v as number)}</p></div>
            ))}
          </div>
          <ul className="space-y-2">{result.recommendations.map((r: any, i: number) => (
            <li key={i} className="p-3 rounded-2xl border border-sand text-sm">
              <p className="text-[11px] uppercase tracking-wide text-terracotta font-bold">{r.type.replace(/_/g, " ")}</p>
              <p className="text-espresso">{r.title || r.name ? <b>{r.title || r.name}. </b> : null}{r.why}</p>
              {r.type === "nearby_opted_in_buyer" && r.buyer_id && (
                sent[r.buyer_id] ? <p className="text-xs text-green-700 mt-1">Sent with your approval.</p> : (
                  <div className="flex gap-2 mt-2">
                    <input value={msg[r.buyer_id] || ""} onChange={(e) => setMsg({ ...msg, [r.buyer_id]: e.target.value })} placeholder="Your message to this buyer"
                      className="flex-1 px-3 py-1.5 rounded-xl border border-sand bg-ivory text-xs" aria-label="Message to buyer" />
                    <button disabled={(msg[r.buyer_id] || "").length < 5} onClick={() => contact(r.buyer_id)} className="px-3 py-1.5 rounded-xl bg-espresso text-gold text-xs disabled:opacity-40">Approve & send</button>
                  </div>
                ))}
            </li>
          ))}</ul>
        </div>
      )}
    </Card>
  );
};
